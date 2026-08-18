import sqlite3
import json
import time
from typing import Dict, Any, List, Optional
from app.config import settings

def get_db_connection():
    conn = sqlite3.connect(settings.SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Documents table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            doc_id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            file_type TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            chunk_count INTEGER DEFAULT 0,
            upload_time REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            error_message TEXT
        )
    """)

    # Ingestion Jobs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ingestion_jobs (
            job_id TEXT PRIMARY KEY,
            doc_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            status TEXT NOT NULL,
            progress INTEGER DEFAULT 0,
            message TEXT,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)

    # Embeddings Cache table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS embedding_cache (
            chunk_hash TEXT PRIMARY KEY,
            embedding_json TEXT NOT NULL,
            created_at REAL NOT NULL
        )
    """)

    # Query Telemetry table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS query_telemetry (
            query_id TEXT PRIMARY KEY,
            user_query TEXT NOT NULL,
            rewritten_query TEXT,
            retrieved_chunk_count INTEGER,
            latency_parse_ms REAL,
            latency_vector_ms REAL,
            latency_bm25_ms REAL,
            latency_rerank_ms REAL,
            latency_llm_ms REAL,
            latency_verify_ms REAL,
            latency_total_ms REAL,
            tokens_in INTEGER,
            tokens_out INTEGER,
            estimated_cost REAL,
            verified_supported BOOLEAN,
            timestamp REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()

# Helper Functions
def add_document(doc_id: str, filename: str, file_type: str, file_size: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO documents (doc_id, filename, file_type, file_size, chunk_count, upload_time, status)
        VALUES (?, ?, ?, ?, 0, ?, 'processing')
    """, (doc_id, filename, file_type, file_size, time.time()))
    conn.commit()
    conn.close()

def update_document_status(doc_id: str, status: str, chunk_count: int = 0, error: Optional[str] = None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE documents
        SET status = ?, chunk_count = ?, error_message = ?
        WHERE doc_id = ?
    """, (status, chunk_count, error, doc_id))
    conn.commit()
    conn.close()

def get_all_documents() -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents ORDER BY upload_time DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_document(doc_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
    conn.commit()
    conn.close()

def create_ingestion_job(job_id: str, doc_id: str, filename: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    now = time.time()
    cursor.execute("""
        INSERT INTO ingestion_jobs (job_id, doc_id, filename, status, progress, message, created_at, updated_at)
        VALUES (?, ?, ?, 'queued', 0, 'Job queued', ?, ?)
    """, (job_id, doc_id, filename, now, now))
    conn.commit()
    conn.close()

def update_ingestion_job(job_id: str, status: str, progress: int, message: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE ingestion_jobs
        SET status = ?, progress = ?, message = ?, updated_at = ?
        WHERE job_id = ?
    """, (status, progress, message, time.time(), job_id))
    conn.commit()
    conn.close()

def get_ingestion_job(job_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ingestion_jobs WHERE job_id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def save_telemetry(data: Dict[str, Any]):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO query_telemetry (
            query_id, user_query, rewritten_query, retrieved_chunk_count,
            latency_parse_ms, latency_vector_ms, latency_bm25_ms, latency_rerank_ms,
            latency_llm_ms, latency_verify_ms, latency_total_ms, tokens_in,
            tokens_out, estimated_cost, verified_supported, timestamp
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("query_id"), data.get("user_query"), data.get("rewritten_query"),
        data.get("retrieved_chunk_count", 0),
        data.get("latency_parse_ms", 0.0), data.get("latency_vector_ms", 0.0),
        data.get("latency_bm25_ms", 0.0), data.get("latency_rerank_ms", 0.0),
        data.get("latency_llm_ms", 0.0), data.get("latency_verify_ms", 0.0),
        data.get("latency_total_ms", 0.0), data.get("tokens_in", 0),
        data.get("tokens_out", 0), data.get("estimated_cost", 0.0),
        data.get("verified_supported", True), time.time()
    ))
    conn.commit()
    conn.close()

# Run DB initialization at import time
init_db()
