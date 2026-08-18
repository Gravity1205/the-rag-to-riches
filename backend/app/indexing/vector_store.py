import json
import time
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.ingestion.chunker import Chunk
from app.indexing.cache import embedding_cache

class VectorStore:
    """ChromaDB Vector Store Manager with local SentenceTransformers embedding generation and caching."""

    def __init__(self):
        self.client = chromadb.PersistentClient(path=str(settings.CHROMA_DB_DIR))
        self.collection = self.client.get_or_create_collection(
            name="rag_documents",
            metadata={"hnsw:space": "cosine"}
        )
        self._embedder: Optional[SentenceTransformer] = None

    @property
    def embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            # Lazy load model for fast app initialization
            self._embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
        return self._embedder

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Batched embedding computation with hash cache lookup."""
        embeddings: List[Optional[List[float]]] = [None] * len(texts)
        uncached_indices = []
        uncached_texts = []

        for idx, text in enumerate(texts):
            cached_emb = embedding_cache.get(text)
            if cached_emb:
                embeddings[idx] = cached_emb
            else:
                uncached_indices.append(idx)
                uncached_texts.append(text)

        if uncached_texts:
            computed_vectors = self.embedder.encode(
                uncached_texts,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=True
            ).tolist()

            for i, idx in enumerate(uncached_indices):
                vec = computed_vectors[i]
                embeddings[idx] = vec
                embedding_cache.set(uncached_texts[i], vec)

        return embeddings  # type: ignore

    def add_chunks(self, chunks: List[Chunk]):
        if not chunks:
            return

        texts = [c.text for c in chunks]
        embeddings = self.embed_texts(texts)

        ids = [c.chunk_id for c in chunks]
        metadatas = [
            {
                "doc_id": c.doc_id,
                "doc_name": c.doc_name,
                "page_number": c.page_number,
                "section_heading": c.section_heading,
                "chunk_index": c.chunk_index,
                "token_count": c.token_count
            }
            for c in chunks
        ]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

    def search(self, query: str, top_k: int = 10, doc_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        query_vector = self.embed_texts([query])[0]
        
        where_filter = None
        if doc_ids:
            if len(doc_ids) == 1:
                where_filter = {"doc_id": doc_ids[0]}
            else:
                where_filter = {"$or": [{"doc_id": d} for d in doc_ids]}

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        search_results = []
        if results and results.get("ids") and results["ids"][0]:
            ids = results["ids"][0]
            docs = results["documents"][0]
            metas = results["metadatas"][0]
            dists = results["distances"][0]

            for chunk_id, text, meta, dist in zip(ids, docs, metas, dists):
                # Cosine distance to similarity score
                similarity = 1.0 - dist
                search_results.append({
                    "chunk_id": chunk_id,
                    "doc_id": meta["doc_id"],
                    "doc_name": meta["doc_name"],
                    "text": text,
                    "page_number": meta["page_number"],
                    "section_heading": meta["section_heading"],
                    "chunk_index": meta["chunk_index"],
                    "token_count": meta["token_count"],
                    "vector_score": float(similarity)
                })

        return search_results

    def delete_document_chunks(self, doc_id: str):
        self.collection.delete(where={"doc_id": doc_id})

vector_store = VectorStore()
