import io
from pathlib import Path
from typing import List, Dict, Any, Tuple
from bs4 import BeautifulSoup
import pandas as pd
import pypdf
import docx

from app.utils.logging_config import logger


class DocumentChunkRaw:
    def __init__(self, text: str, page_number: int = 1, section: str = "General"):
        self.text = text
        self.page_number = page_number
        self.section = section


def load_pdf(file_bytes: bytes) -> Tuple[List[DocumentChunkRaw], int]:
    """Extract text page by page from PDF bytes."""
    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
    raw_pages = []
    total_pages = len(reader.pages)
    for idx, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            raw_pages.append(DocumentChunkRaw(text=text.strip(), page_number=idx + 1, section=f"Page {idx+1}"))
    return raw_pages, total_pages


def load_docx(file_bytes: bytes) -> Tuple[List[DocumentChunkRaw], int]:
    """Extract paragraphs and tables from DOCX bytes."""
    doc = docx.Document(io.BytesIO(file_bytes))
    full_text = []
    current_section = "General Policy"
    page_count = 1

    for para in doc.paragraphs:
        t = para.text.strip()
        if not t:
            continue
        if para.style and "Heading" in para.style.name:
            current_section = t
        full_text.append(t)

    # Process tables if present
    for table in doc.tables:
        table_rows = []
        for row in table.rows:
            row_vals = [cell.text.strip() for cell in row.cells]
            table_rows.append(" | ".join(row_vals))
        if table_rows:
            full_text.append("\n" + "\n".join(table_rows))

    combined_text = "\n\n".join(full_text)
    return [DocumentChunkRaw(text=combined_text, page_number=1, section=current_section)], page_count


def load_txt(file_bytes: bytes) -> Tuple[List[DocumentChunkRaw], int]:
    """Extract text from TXT bytes."""
    text = file_bytes.decode("utf-8", errors="ignore").strip()
    return [DocumentChunkRaw(text=text, page_number=1, section="Document Main")], 1


def load_html(file_bytes: bytes) -> Tuple[List[DocumentChunkRaw], int]:
    """Extract structured text from HTML bytes."""
    soup = BeautifulSoup(file_bytes, "html.parser")
    for script_or_style in soup(["script", "style", "nav", "footer", "header"]):
        script_or_style.extract()
    text = soup.get_text(separator="\n").strip()
    lines = (line.strip() for line in text.splitlines())
    clean_text = "\n".join(chunk for chunk in lines if chunk)
    return [DocumentChunkRaw(text=clean_text, page_number=1, section="Web Content")], 1


def load_csv(file_bytes: bytes) -> Tuple[List[DocumentChunkRaw], int]:
    """Extract text representation from CSV bytes."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    markdown_table = df.to_markdown(index=False)
    return [DocumentChunkRaw(text=markdown_table, page_number=1, section="CSV Table Data")], 1


def load_xlsx(file_bytes: bytes) -> Tuple[List[DocumentChunkRaw], int]:
    """Extract text representation from Excel sheets."""
    excel_file = pd.ExcelFile(io.BytesIO(file_bytes))
    raw_chunks = []
    for sheet_name in excel_file.sheet_names:
        df = pd.read_excel(excel_file, sheet_name=sheet_name)
        if not df.empty:
            sheet_md = f"Sheet: {sheet_name}\n" + df.to_markdown(index=False)
            raw_chunks.append(DocumentChunkRaw(text=sheet_md, page_number=1, section=f"Sheet {sheet_name}"))
    return raw_chunks, len(excel_file.sheet_names)


def load_document_bytes(file_bytes: bytes, file_type: str) -> Tuple[List[DocumentChunkRaw], int]:
    """Unified document loader routing by file extension/type."""
    ft = file_type.lower().lstrip(".")
    if ft == "pdf":
        return load_pdf(file_bytes)
    elif ft in ("docx", "doc"):
        return load_docx(file_bytes)
    elif ft == "txt":
        return load_txt(file_bytes)
    elif ft in ("html", "htm"):
        return load_html(file_bytes)
    elif ft == "csv":
        return load_csv(file_bytes)
    elif ft in ("xlsx", "xls"):
        return load_xlsx(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: {file_type}")
