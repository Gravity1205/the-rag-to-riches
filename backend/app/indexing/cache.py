import hashlib
import json
import time
from typing import Optional, List
from app.db.database import get_db_connection

class EmbeddingCache:
    """SHA-256 content-addressed embedding vector cache."""

    @staticmethod
    def get_hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def get(self, text: str) -> Optional[List[float]]:
        chunk_hash = self.get_hash(text)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT embedding_json FROM embedding_cache WHERE chunk_hash = ?", (chunk_hash,))
        row = cursor.fetchone()
        conn.close()
        if row:
            try:
                return json.loads(row["embedding_json"])
            except Exception:
                return None
        return None

    def set(self, text: str, embedding: List[float]):
        chunk_hash = self.get_hash(text)
        embedding_json = json.dumps(embedding)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO embedding_cache (chunk_hash, embedding_json, created_at)
            VALUES (?, ?, ?)
        """, (chunk_hash, embedding_json, time.time()))
        conn.commit()
        conn.close()

embedding_cache = EmbeddingCache()
