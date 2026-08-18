import time
from typing import List, Dict, Any, Optional
from app.config import settings
from app.indexing.vector_store import vector_store
from app.indexing.bm25_store import bm25_store

class HybridRetriever:
    """Hybrid Search Retriever combining Vector Embeddings + BM25 Keywords with Reciprocal Rank Fusion (RRF)."""

    def retrieve(
        self,
        query: str,
        top_k: int = 15,
        doc_ids: Optional[List[str]] = None,
        hybrid_enabled: Optional[bool] = None
    ) -> Dict[str, Any]:
        
        use_hybrid = settings.ENABLE_HYBRID_SEARCH if hybrid_enabled is None else hybrid_enabled

        start_v = time.time()
        vector_results = vector_store.search(query=query, top_k=top_k, doc_ids=doc_ids)
        latency_vector = (time.time() - start_v) * 1000.0

        if not use_hybrid:
            # Pure vector search path
            for r in vector_results:
                r["rrf_score"] = r["vector_score"]
                r["retrieval_source"] = "vector_only"
            return {
                "results": vector_results[:top_k],
                "latency_vector_ms": latency_vector,
                "latency_bm25_ms": 0.0
            }

        start_b = time.time()
        bm25_results = bm25_store.search(query=query, top_k=top_k, doc_ids=doc_ids)
        latency_bm25 = (time.time() - start_b) * 1000.0

        # Perform Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[str, float] = {}
        chunk_map: Dict[str, Dict[str, Any]] = {}
        k_const = settings.RRF_K_CONSTANT

        # Process Vector Ranks
        for rank, item in enumerate(vector_results, start=1):
            c_id = item["chunk_id"]
            rrf_scores[c_id] = rrf_scores.get(c_id, 0.0) + (1.0 / (k_const + rank))
            if c_id not in chunk_map:
                item["vector_rank"] = rank
                item["bm25_rank"] = None
                chunk_map[c_id] = item
            else:
                chunk_map[c_id]["vector_rank"] = rank

        # Process BM25 Ranks
        for rank, item in enumerate(bm25_results, start=1):
            c_id = item["chunk_id"]
            rrf_scores[c_id] = rrf_scores.get(c_id, 0.0) + (1.0 / (k_const + rank))
            if c_id not in chunk_map:
                item["vector_rank"] = None
                item["bm25_rank"] = rank
                chunk_map[c_id] = item
            else:
                chunk_map[c_id]["bm25_rank"] = rank
                chunk_map[c_id]["bm25_score"] = item.get("bm25_score", 0.0)

        # Sort candidate chunks by RRF Score
        fused_results = []
        sorted_chunk_ids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)

        for cid in sorted_chunk_ids:
            chunk_data = chunk_map[cid]
            chunk_data["rrf_score"] = rrf_scores[cid]
            
            v_rank = chunk_data.get("vector_rank")
            b_rank = chunk_data.get("bm25_rank")
            if v_rank and b_rank:
                chunk_data["retrieval_source"] = "hybrid_both"
            elif v_rank:
                chunk_data["retrieval_source"] = "vector_only"
            else:
                chunk_data["retrieval_source"] = "bm25_only"

            fused_results.append(chunk_data)

        return {
            "results": fused_results[:top_k],
            "latency_vector_ms": latency_vector,
            "latency_bm25_ms": latency_bm25
        }

hybrid_retriever = HybridRetriever()
