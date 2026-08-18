import re
import pickle
import os
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi
from app.config import settings
from app.ingestion.chunker import Chunk

def tokenize(text: str) -> List[str]:
    """Clean alphanumeric tokenization for BM25 keyword matching."""
    return re.findall(r"\w+", text.lower())

class BM25IndexStore:
    """Persistent BM25 Keyword Search Index Manager."""

    def __init__(self):
        self.chunks: List[Dict[str, Any]] = []
        self.corpus_tokens: List[List[str]] = []
        self.bm25: Optional[BM25Okapi] = None
        self._load_index()

    def _load_index(self):
        if settings.BM25_INDEX_PATH.exists():
            try:
                with open(settings.BM25_INDEX_PATH, "rb") as f:
                    data = pickle.load(f)
                    self.chunks = data.get("chunks", [])
                    self.corpus_tokens = data.get("corpus_tokens", [])
                    if self.corpus_tokens:
                        self.bm25 = BM25Okapi(self.corpus_tokens)
            except Exception:
                self.chunks = []
                self.corpus_tokens = []
                self.bm25 = None

    def _save_index(self):
        with open(settings.BM25_INDEX_PATH, "wb") as f:
            pickle.dump({
                "chunks": self.chunks,
                "corpus_tokens": self.corpus_tokens
            }, f)

    def add_chunks(self, chunks: List[Chunk]):
        if not chunks:
            return

        new_chunk_dicts = [
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "doc_name": c.doc_name,
                "text": c.text,
                "page_number": c.page_number,
                "section_heading": c.section_heading,
                "chunk_index": c.chunk_index,
                "token_count": c.token_count
            }
            for c in chunks
        ]

        new_tokens = [tokenize(c.text) for c in chunks]

        self.chunks.extend(new_chunk_dicts)
        self.corpus_tokens.extend(new_tokens)

        if self.corpus_tokens:
            self.bm25 = BM25Okapi(self.corpus_tokens)
        self._save_index()

    def search(self, query: str, top_k: int = 10, doc_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        if not self.bm25 or not self.chunks:
            return []

        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)

        # Filter and rank candidates
        candidate_indices = range(len(self.chunks))
        if doc_ids:
            candidate_indices = [i for i, c in enumerate(self.chunks) if c["doc_id"] in doc_ids]

        if not candidate_indices:
            return []

        # Sort candidate indices by score
        ranked_indices = sorted(candidate_indices, key=lambda i: scores[i], reverse=True)[:top_k]

        max_score = max(scores) if max(scores) > 0 else 1.0

        results = []
        for idx in ranked_indices:
            score = scores[idx]
            if score <= 0 and len(results) >= 5:
                continue
            
            c = dict(self.chunks[idx])
            c["bm25_score"] = float(score)
            c["normalized_bm25_score"] = float(score / max_score)
            results.append(c)

        return results

    def delete_document_chunks(self, doc_id: str):
        indices_to_keep = [i for i, c in enumerate(self.chunks) if c["doc_id"] != doc_id]
        self.chunks = [self.chunks[i] for i in indices_to_keep]
        self.corpus_tokens = [self.corpus_tokens[i] for i in indices_to_keep]

        if self.corpus_tokens:
            self.bm25 = BM25Okapi(self.corpus_tokens)
        else:
            self.bm25 = None
        self._save_index()

bm25_store = BM25IndexStore()
