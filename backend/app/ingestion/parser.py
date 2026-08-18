import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class DocumentElement(BaseModel):
    element_type: str  # 'heading', 'paragraph', 'table'
    content: str
    page_number: int
    section_heading: str

class ParsedDocument(BaseModel):
    filename: str
    file_type: str
    total_pages: int
    elements: List[DocumentElement]

class DocumentParser:
    """Production-grade Document Parser supporting PDF, DOCX, TXT, MD with layout and structure preservation."""

    def parse(self, file_path: str) -> ParsedDocument:
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext == ".pdf":
            return self._parse_pdf(file_path)
        elif ext in [".docx", ".doc"]:
            return self._parse_docx(file_path)
        elif ext in [".txt", ".md"]:
            return self._parse_text_or_md(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")

    def _parse_pdf(self, file_path: str) -> ParsedDocument:
        import fitz  # PyMuPDF

        elements: List[DocumentElement] = []
        doc = fitz.open(file_path)
        current_heading = "Introduction"

        for page_num, page in enumerate(doc, start=1):
            # 1. Check for tables using PyMuPDF find_tables()
            table_spans = []
            try:
                tables = page.find_tables()
                for table in tables:
                    table_spans.append(table.bbox)
                    markdown_table = self._convert_pymupdf_table_to_md(table.extract())
                    if markdown_table.strip():
                        elements.append(DocumentElement(
                            element_type="table",
                            content=markdown_table,
                            page_number=page_num,
                            section_heading=current_heading
                        ))
            except Exception:
                pass  # Fallback if table extraction has minor issues

            # 2. Extract text blocks
            blocks = page.get_text("blocks")
            for block in blocks:
                # block layout: (x0, y0, x1, y1, text, block_no, block_type)
                if len(block) >= 5:
                    text = block[4].strip()
                    if not text:
                        continue

                    # Check heading heuristic (short text, no trailing period, capitalization or '#' mark)
                    if self._is_heading(text):
                        current_heading = text.lstrip("#").strip()
                        elements.append(DocumentElement(
                            element_type="heading",
                            content=text,
                            page_number=page_num,
                            section_heading=current_heading
                        ))
                    else:
                        elements.append(DocumentElement(
                            element_type="paragraph",
                            content=text,
                            page_number=page_num,
                            section_heading=current_heading
                        ))

        doc.close()
        return ParsedDocument(
            filename=Path(file_path).name,
            file_type="pdf",
            total_pages=len(doc) if 'doc' in locals() and doc else 1,
            elements=elements
        )

    def _parse_docx(self, file_path: str) -> ParsedDocument:
        import docx

        doc = docx.Document(file_path)
        elements: List[DocumentElement] = []
        current_heading = "General"

        for p in doc.paragraphs:
            text = p.text.strip()
            if not text:
                continue

            if p.style and p.style.name.startswith("Heading"):
                current_heading = text
                elements.append(DocumentElement(
                    element_type="heading",
                    content=text,
                    page_number=1,
                    section_heading=current_heading
                ))
            else:
                if self._is_heading(text):
                    current_heading = text
                    elements.append(DocumentElement(
                        element_type="heading",
                        content=text,
                        page_number=1,
                        section_heading=current_heading
                    ))
                else:
                    elements.append(DocumentElement(
                        element_type="paragraph",
                        content=text,
                        page_number=1,
                        section_heading=current_heading
                    ))

        # Handle tables in DOCX
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells]
                table_data.append(row_cells)
            
            md_table = self._convert_pymupdf_table_to_md(table_data)
            if md_table.strip():
                elements.append(DocumentElement(
                    element_type="table",
                    content=md_table,
                    page_number=1,
                    section_heading=current_heading
                ))

        return ParsedDocument(
            filename=Path(file_path).name,
            file_type="docx",
            total_pages=1,
            elements=elements
        )

    def _parse_text_or_md(self, file_path: str) -> ParsedDocument:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        elements: List[DocumentElement] = []
        paragraphs = content.split("\n\n")
        current_heading = "Overview"

        for p in paragraphs:
            text = p.strip()
            if not text:
                continue

            if text.startswith("#") or self._is_heading(text):
                current_heading = text.lstrip("#").strip()
                elements.append(DocumentElement(
                    element_type="heading",
                    content=text,
                    page_number=1,
                    section_heading=current_heading
                ))
            else:
                elements.append(DocumentElement(
                    element_type="paragraph",
                    content=text,
                    page_number=1,
                    section_heading=current_heading
                ))

        return ParsedDocument(
            filename=Path(file_path).name,
            file_type=Path(file_path).suffix.lstrip("."),
            total_pages=1,
            elements=elements
        )

    def _is_heading(self, text: str) -> bool:
        lines = text.strip().split("\n")
        if len(lines) > 2:
            return False
        first_line = lines[0].strip()
        if first_line.startswith("#"):
            return True
        if len(first_line) < 60 and not first_line.endswith(".") and (first_line.isupper() or first_line.istitle()):
            return True
        return False

    def _convert_pymupdf_table_to_md(self, rows: List[List[Any]]) -> str:
        if not rows:
            return ""
        
        md_lines = []
        # Header row
        header = [str(cell or "").replace("\n", " ").strip() for cell in rows[0]]
        md_lines.append("| " + " | ".join(header) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(header)) + " |")

        for row in rows[1:]:
            cells = [str(cell or "").replace("\n", " ").strip() for cell in row]
            if len(cells) < len(header):
                cells.extend([""] * (len(header) - len(cells)))
            elif len(cells) > len(header):
                cells = cells[:len(header)]
            md_lines.append("| " + " | ".join(cells) + " |")

        return "\n".join(md_lines)
