import uuid
import time
from typing import List, Dict, Any, Optional, AsyncGenerator
from app.config import settings
from app.retrieval.query_rewriter import query_rewriter
from app.retrieval.hybrid import hybrid_retriever
from app.retrieval.reranker import reranker
from app.retrieval.context_builder import context_builder, estimate_tokens
from app.generation.llm import llm_client, SYSTEM_PROMPT
from app.generation.verifier import answer_verifier
from app.db.database import save_telemetry

class RAGPipeline:
    """Full Production RAG Pipeline Orchestrator."""

    def process_query_sync(
        self,
        query: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        doc_ids: Optional[List[str]] = None,
        semantic_chunking: bool = True,
        hybrid_enabled: bool = True,
        rerank_enabled: bool = True,
        query_rewrite_enabled: bool = True,
        verify_enabled: bool = True
    ) -> Dict[str, Any]:
        """Non-streaming complete execution pipeline (used for Eval Harness & API queries)."""

        query_id = f"q_{uuid.uuid4().hex[:8]}"
        t_start_total = time.time()

        # Step 1: Query Rewriting
        t0 = time.time()
        if query_rewrite_enabled:
            rewritten_query = query_rewriter.rewrite_query(query, conversation_history)
        else:
            rewritten_query = query
        latency_parse_ms = (time.time() - t0) * 1000.0

        # Step 2: Hybrid Retrieval
        retrieval_res = hybrid_retriever.retrieve(
            query=rewritten_query,
            top_k=settings.HYBRID_TOP_K,
            doc_ids=doc_ids,
            hybrid_enabled=hybrid_enabled
        )
        candidates = retrieval_res["results"]
        lat_vec = retrieval_res["latency_vector_ms"]
        lat_bm25 = retrieval_res["latency_bm25_ms"]

        # Step 3: Cross-Encoder Reranking
        rerank_res = reranker.rerank(
            query=rewritten_query,
            candidates=candidates,
            top_n=settings.RERANK_TOP_N,
            rerank_enabled=rerank_enabled
        )
        reranked_chunks = rerank_res["results"]
        lat_rerank = rerank_res["latency_rerank_ms"]

        # Step 4: Context Assembly
        context_data = context_builder.build_context(reranked_chunks)
        formatted_context = context_data["context_str"]
        chunks_used = context_data["chunks_used"]

        # Step 5: LLM Generation
        t_llm_start = time.time()
        if not formatted_context.strip():
            answer = "I cannot answer this question based on the provided document context."
        else:
            sys_prompt = SYSTEM_PROMPT.format(context=formatted_context)
            answer = llm_client.generate_response_sync(query, sys_prompt)
        lat_llm = (time.time() - t_llm_start) * 1000.0

        # Step 6: Answer Verification
        verify_res = answer_verifier.verify_answer(
            generated_answer=answer,
            retrieved_chunks=chunks_used,
            verifier_enabled=verify_enabled
        )
        lat_verify = verify_res["latency_verify_ms"]

        t_total_ms = (time.time() - t_start_total) * 1000.0

        # Tokens & Cost Estimation
        tokens_in = estimate_tokens(query) + estimate_tokens(formatted_context)
        tokens_out = estimate_tokens(answer)
        cost = (tokens_in / 1_000_000.0) * settings.INPUT_COST_PER_1M + (tokens_out / 1_000_000.0) * settings.OUTPUT_COST_PER_1M

        telemetry = {
            "query_id": query_id,
            "user_query": query,
            "rewritten_query": rewritten_query,
            "retrieved_chunk_count": len(chunks_used),
            "latency_parse_ms": round(latency_parse_ms, 2),
            "latency_vector_ms": round(lat_vec, 2),
            "latency_bm25_ms": round(lat_bm25, 2),
            "latency_rerank_ms": round(lat_rerank, 2),
            "latency_llm_ms": round(lat_llm, 2),
            "latency_verify_ms": round(lat_verify, 2),
            "latency_total_ms": round(t_total_ms, 2),
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "estimated_cost": round(cost, 6),
            "verified_supported": verify_res["verified_supported"]
        }

        save_telemetry(telemetry)

        return {
            "query_id": query_id,
            "user_query": query,
            "rewritten_query": rewritten_query,
            "answer": answer,
            "citations": [
                {
                    "citation_id": c["citation_id"],
                    "doc_name": c["doc_name"],
                    "page_number": c["page_number"],
                    "section_heading": c["section_heading"],
                    "text": c["text"],
                    "source_idx": c["source_idx"]
                }
                for c in chunks_used
            ],
            "retrieved_chunks": chunks_used,
            "all_candidates": candidates,
            "verification": verify_res,
            "telemetry": telemetry
        }

    async def stream_query_response(
        self,
        query: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        doc_ids: Optional[List[str]] = None
    ) -> AsyncGenerator[str, None]:
        """Streaming response generator emitting SSE JSON payloads for UI rendering."""

        t_start = time.time()
        query_id = f"q_{uuid.uuid4().hex[:8]}"

        # 1. Query Rewrite
        t0 = time.time()
        rewritten_query = query_rewriter.rewrite_query(query, conversation_history)
        lat_parse = (time.time() - t0) * 1000.0

        # 2. Hybrid Search
        retrieval_res = hybrid_retriever.retrieve(
            query=rewritten_query,
            top_k=settings.HYBRID_TOP_K,
            doc_ids=doc_ids
        )
        candidates = retrieval_res["results"]
        lat_vec = retrieval_res["latency_vector_ms"]
        lat_bm25 = retrieval_res["latency_bm25_ms"]

        # 3. Reranking
        rerank_res = reranker.rerank(
            query=rewritten_query,
            candidates=candidates,
            top_n=settings.RERANK_TOP_N
        )
        reranked = rerank_res["results"]
        lat_rerank = rerank_res["latency_rerank_ms"]

        # 4. Context Assembly
        context_data = context_builder.build_context(reranked)
        formatted_context = context_data["context_str"]
        chunks_used = context_data["chunks_used"]

        citations = [
            {
                "citation_id": c["citation_id"],
                "doc_name": c["doc_name"],
                "page_number": c["page_number"],
                "section_heading": c["section_heading"],
                "text": c["text"],
                "source_idx": c["source_idx"]
            }
            for c in chunks_used
        ]

        # Emit initial Metadata SSE packet
        init_meta = {
            "type": "metadata",
            "query_id": query_id,
            "rewritten_query": rewritten_query,
            "citations": citations,
            "retrieved_chunks": chunks_used
        }
        yield f"data: {json.dumps(init_meta)}\n\n"

        # 5. LLM Stream
        t_llm = time.time()
        full_answer_acc = []

        if not formatted_context.strip():
            no_ctx_msg = "I cannot answer this question based on the provided document context."
            yield f"data: {json.dumps({'type': 'token', 'token': no_ctx_msg})}\n\n"
            full_answer_acc.append(no_ctx_msg)
        else:
            sys_prompt = SYSTEM_PROMPT.format(context=formatted_context)
            async for token in llm_client.generate_response_stream(query, sys_prompt):
                full_answer_acc.append(token)
                yield f"data: {json.dumps({'type': 'token', 'token': token})}\n\n"

        lat_llm_ms = (time.time() - t_llm) * 1000.0
        full_answer = "".join(full_answer_acc)

        # 6. Verification
        verify_res = answer_verifier.verify_answer(full_answer, chunks_used)

        t_total_ms = (time.time() - t_start) * 1000.0
        tokens_in = estimate_tokens(query) + estimate_tokens(formatted_context)
        tokens_out = estimate_tokens(full_answer)
        cost = (tokens_in / 1_000_000.0) * settings.INPUT_COST_PER_1M + (tokens_out / 1_000_000.0) * settings.OUTPUT_COST_PER_1M

        telemetry = {
            "query_id": query_id,
            "user_query": query,
            "rewritten_query": rewritten_query,
            "retrieved_chunk_count": len(chunks_used),
            "latency_parse_ms": round(lat_parse, 2),
            "latency_vector_ms": round(lat_vec, 2),
            "latency_bm25_ms": round(lat_bm25, 2),
            "latency_rerank_ms": round(lat_rerank, 2),
            "latency_llm_ms": round(lat_llm_ms, 2),
            "latency_verify_ms": round(verify_res["latency_verify_ms"], 2),
            "latency_total_ms": round(t_total_ms, 2),
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "estimated_cost": round(cost, 6),
            "verified_supported": verify_res["verified_supported"]
        }

        save_telemetry(telemetry)

        # Emit completion packet with telemetry and verification
        done_pkt = {
            "type": "done",
            "verification": verify_res,
            "telemetry": telemetry
        }
        yield f"data: {json.dumps(done_pkt)}\n\n"

rag_pipeline = RAGPipeline()
