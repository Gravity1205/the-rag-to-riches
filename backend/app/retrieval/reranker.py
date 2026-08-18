import time
from typing import List, Dict, Any, Optional
from sentence_transformers import CrossEncoder
from app.config import settings

class Reranker:
    """Cross-Encoder Reranker using HuggingFace sentence-transformers CrossEncoder."""

    def __init__(self):
        self._model: Optional[CrossEncoder] = None

    @property
    def model(self) -> CrossEncoder:
        if self._model is None:
            # Lazy loading cross-encoder model
            self._model = CrossEncoder(settings.RERANKER_MODEL)
        return self._model

    def rerank(
        self,
        query: str,
        candidates: List[Dict[str, Any]],
        top_n: int = 5,
        rerank_enabled: Optional[bool] = None
    ) -> Dict[str, Any]:
        
        use_rerank = settings.ENABLE_RERANKING if rerank_enabled is None else rerank_enabled

        if not candidates:
            return {"results": [], "latency_rerank_ms": 0.0}

        if not use_rerank:
            # Reranking bypassed (Baseline path)
            for c in candidates:
                c["rerank_score"] = c.get("rrf_score", c.get("vector_score", 0.0))
            return {
                "results": candidates[:top_n],
                "latency_rerank_ms": 0.0
            }

        start_time = time.time()

        # Build query-chunk text pairs
        pairs = [(query, c["text"]) for c in candidates]

        # Compute cross-encoder relevance scores
        scores = self.model.predict(pairs, batch_size=16)

        reranked_candidates = []
        for candidate, score in zip(candidates, scores):
            c_copy = dict(candidate)
            c_copy["rerank_score"] = float(score)
            reranked_candidates.append(c_copy)

        # Sort by rerank_score descending
        reranked_candidates.sort(key=lambda x: x["rerank_score"], reverse=True)
        top_results = reranked_candidates[:top_n]

        latency_ms = (time.time() - start_time) * 1000.0

        return {
            "results": top_results,
            "latency_rerank_ms": latency_ms
        }

reranker = Reranker()
