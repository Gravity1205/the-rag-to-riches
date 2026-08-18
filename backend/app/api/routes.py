import uuid
import os
import shutil
import time
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.db.database import (
    add_document, update_document_status, get_all_documents, delete_document,
    create_ingestion_job, update_ingestion_job, get_ingestion_job, get_db_connection
)
from app.ingestion.parser import DocumentParser
from app.ingestion.chunker import DocumentChunker
from app.indexing.vector_store import vector_store
from app.indexing.bm25_store import bm25_store
from app.generation.pipeline import rag_pipeline

router = APIRouter()
parser = DocumentParser()
chunker = DocumentChunker()

# --- Background Task Worker ---
def run_async_ingestion_job(job_id: str, doc_id: str, file_path: str, filename: str):
    try:
        update_ingestion_job(job_id, "processing", 10, "Parsing document layout and tables...")
        parsed_doc = parser.parse(file_path)

        update_ingestion_job(job_id, "processing", 40, "Performing semantic header-aware chunking...")
        chunks = chunker.chunk_document(parsed_doc, doc_id, semantic=settings.ENABLE_SEMANTIC_CHUNKING)

        update_ingestion_job(job_id, "processing", 65, "Generating embeddings and indexing in Vector DB...")
        vector_store.add_chunks(chunks)

        update_ingestion_job(job_id, "processing", 85, "Updating BM25 keyword index...")
        bm25_store.add_chunks(chunks)

        update_document_status(doc_id, "ready", chunk_count=len(chunks))
        update_ingestion_job(job_id, "completed", 100, f"Successfully indexed {len(chunks)} chunks.")

    except Exception as e:
        error_msg = str(e)
        update_document_status(doc_id, "error", error=error_msg)
        update_ingestion_job(job_id, "failed", 0, f"Ingestion error: {error_msg}")

# --- API Data Models ---
class ChatRequest(BaseModel):
    query: str
    conversation_history: Optional[List[Dict[str, str]]] = Field(default_factory=list)
    doc_ids: Optional[List[str]] = None

# --- Routes ---

@router.get("/health")
def health_check():
    return {"status": "online", "project": settings.PROJECT_NAME}

@router.post("/documents/upload")
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...)
):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    jobs = []
    for file in files:
        doc_id = f"doc_{uuid.uuid4().hex[:8]}"
        job_id = f"job_{uuid.uuid4().hex[:8]}"
        file_path = os.path.join(settings.UPLOAD_DIR, f"{doc_id}_{file.filename}")

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(file_path)
        ext = os.path.splitext(file.filename)[1].lstrip(".")

        add_document(doc_id, file.filename, ext, file_size)
        create_ingestion_job(job_id, doc_id, file.filename)

        background_tasks.add_task(
            run_async_ingestion_job,
            job_id=job_id,
            doc_id=doc_id,
            file_path=file_path,
            filename=file.filename
        )

        jobs.append({
            "job_id": job_id,
            "doc_id": doc_id,
            "filename": file.filename
        })

    return {"message": f"Queued {len(jobs)} document(s) for ingestion.", "jobs": jobs}

@router.get("/documents/jobs/{job_id}")
def get_job_status(job_id: str):
    job = get_ingestion_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job

@router.get("/documents")
def list_documents():
    docs = get_all_documents()
    return {"documents": docs}

@router.delete("/documents/{doc_id}")
def remove_document(doc_id: str):
    # Purge chunks
    vector_store.delete_document_chunks(doc_id)
    bm25_store.delete_document_chunks(doc_id)
    delete_document(doc_id)
    return {"message": f"Document {doc_id} deleted successfully."}

@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    return StreamingResponse(
        rag_pipeline.stream_query_response(
            query=req.query,
            conversation_history=req.conversation_history,
            doc_ids=req.doc_ids
        ),
        media_type="text/event-stream"
    )

@router.post("/chat/query")
def chat_query(req: ChatRequest):
    result = rag_pipeline.process_query_sync(
        query=req.query,
        conversation_history=req.conversation_history,
        doc_ids=req.doc_ids
    )
    return result

@router.get("/analytics/telemetry")
def get_telemetry_logs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM query_telemetry ORDER BY timestamp DESC LIMIT 50")
    rows = cursor.fetchall()
    conn.close()

    logs = [dict(r) for r in rows]

    if logs:
        avg_total_lat = sum(l["latency_total_ms"] for l in logs) / len(logs)
        total_cost = sum(l["estimated_cost"] for l in logs)
        total_queries = len(logs)
    else:
        avg_total_lat = 0.0
        total_cost = 0.0
        total_queries = 0

    return {
        "summary": {
            "total_queries": total_queries,
            "avg_latency_ms": round(avg_total_lat, 2),
            "total_estimated_cost_usd": round(total_cost, 6)
        },
        "logs": logs
    }
