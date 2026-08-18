import uuid
import re
from typing import List, Dict, Any
from pydantic import BaseModel
from app.ingestion.parser import ParsedDocument, DocumentElement

class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    doc_name: str
    text: str
    page_number: int
    section_heading: str
    chunk_index: int
    token_count: int

def estimate_tokens(text: str) -> int:
    """Approximate token count using word count split heuristic (~1.3 tokens per word)."""
    words = len(text.split())
    return max(1, int(words * 1.3))

class DocumentChunker:
    """Document Chunker providing both Semantic (structure-aware) and Naive (fixed-size) splitting."""

    def __init__(self, target_chunk_size: int = 500, overlap: int = 100):
        self.target_chunk_size = target_chunk_size
        self.overlap = overlap

    def chunk_document(
        self,
        parsed_doc: ParsedDocument,
        doc_id: str,
        semantic: bool = True
    ) -> List[Chunk]:
        if semantic:
            return self._semantic_chunking(parsed_doc, doc_id)
        else:
            return self._naive_fixed_chunking(parsed_doc, doc_id)

    def _semantic_chunking(self, parsed_doc: ParsedDocument, doc_id: str) -> List[Chunk]:
        chunks: List[Chunk] = []
        current_text_blocks = []
        current_page = 1
        current_heading = "Introduction"
        current_token_count = 0
        chunk_idx = 0

        for elem in parsed_doc.elements:
            elem_tokens = estimate_tokens(elem.content)

            # If new heading or target chunk size exceeded, flush current chunk
            if (elem.element_type == "heading" and current_text_blocks) or \
               (current_token_count + elem_tokens > self.target_chunk_size and current_text_blocks):
                
                chunk_text = "\n\n".join(current_text_blocks).strip()
                if chunk_text:
                    c_id = f"{doc_id}_c{chunk_idx:04d}"
                    chunks.append(Chunk(
                        chunk_id=c_id,
                        doc_id=doc_id,
                        doc_name=parsed_doc.filename,
                        text=chunk_text,
                        page_number=current_page,
                        section_heading=current_heading,
                        chunk_index=chunk_idx,
                        token_count=estimate_tokens(chunk_text)
                    ))
                    chunk_idx += 1

                # Reset buffer with overlap if applicable
                current_text_blocks = []
                current_token_count = 0

            if elem.element_type == "heading":
                current_heading = elem.section_heading
                current_page = elem.page_number
            
            current_text_blocks.append(elem.content)
            current_token_count += elem_tokens
            current_page = elem.page_number

        # Flush remaining buffer
        if current_text_blocks:
            chunk_text = "\n\n".join(current_text_blocks).strip()
            if chunk_text:
                c_id = f"{doc_id}_c{chunk_idx:04d}"
                chunks.append(Chunk(
                    chunk_id=c_id,
                    doc_id=doc_id,
                    doc_name=parsed_doc.filename,
                    text=chunk_text,
                    page_number=current_page,
                    section_heading=current_heading,
                    chunk_index=chunk_idx,
                    token_count=estimate_tokens(chunk_text)
                ))

        return chunks

    def _naive_fixed_chunking(self, parsed_doc: ParsedDocument, doc_id: str) -> List[Chunk]:
        """Naive fixed character/word sliding window chunking."""
        full_text = "\n\n".join([e.content for e in parsed_doc.elements])
        words = full_text.split()
        chunks: List[Chunk] = []

        step = max(1, self.target_chunk_size - self.overlap)
        chunk_idx = 0

        for i in range(0, len(words), step):
            chunk_words = words[i: i + self.target_chunk_size]
            if not chunk_words:
                continue
            
            chunk_text = " ".join(chunk_words)
            c_id = f"{doc_id}_naive_c{chunk_idx:04d}"
            chunks.append(Chunk(
                chunk_id=c_id,
                doc_id=doc_id,
                doc_name=parsed_doc.filename,
                text=chunk_text,
                page_number=1,
                section_heading="Document Content",
                chunk_index=chunk_idx,
                token_count=estimate_tokens(chunk_text)
            ))
            chunk_idx += 1

        return chunks
