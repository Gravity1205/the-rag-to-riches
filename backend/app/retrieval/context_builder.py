from typing import List, Dict, Any
from app.config import settings
from app.ingestion.chunker import estimate_tokens

class ContextBuilder:
    """Builds structured context window for LLM prompt, sorted by document location and trimmed to token budget."""

    def build_context(self, chunks: List[Dict[str, Any]], max_tokens: int = settings.MAX_CONTEXT_TOKENS) -> Dict[str, Any]:
        if not chunks:
            return {"context_str": "", "chunks_used": [], "total_tokens": 0}

        # 1. Sort chunks logically by (doc_name, page_number, chunk_index)
        sorted_chunks = sorted(
            chunks,
            key=lambda c: (c.get("doc_name", ""), c.get("page_number", 1), c.get("chunk_index", 0))
        )

        context_blocks = []
        chunks_used = []
        accumulated_tokens = 0

        for idx, c in enumerate(sorted_chunks, start=1):
            doc_name = c.get("doc_name", "document")
            page_num = c.get("page_number", 1)
            section = c.get("section_heading", "General")
            text = c.get("text", "")

            block_str = (
                f"--- [Source Reference {idx}] ---\n"
                f"Document: {doc_name}\n"
                f"Page: {page_num}\n"
                f"Section: {section}\n"
                f"Content:\n{text}\n"
            )

            block_tokens = estimate_tokens(block_str)
            if accumulated_tokens + block_tokens > max_tokens and chunks_used:
                # Token limit reached
                break

            context_blocks.append(block_str)
            c_copy = dict(c)
            c_copy["citation_id"] = f"[Doc: {doc_name}, p.{page_num}]"
            c_copy["source_idx"] = idx
            chunks_used.append(c_copy)
            accumulated_tokens += block_tokens

        formatted_context = "\n".join(context_blocks)

        return {
            "context_str": formatted_context,
            "chunks_used": chunks_used,
            "total_tokens": accumulated_tokens
        }

context_builder = ContextBuilder()
