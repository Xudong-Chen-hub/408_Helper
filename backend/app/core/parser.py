"""
Document text extraction — PDF, DOCX, TXT.
"""
import os
from pathlib import Path


def parse_document(file_path: str) -> str:
    """
    Extract full text from a document file.
    Supports: .pdf, .docx, .txt
    Returns the extracted text as a single string.
    """
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        return _parse_pdf(file_path)
    elif ext in (".docx", ".doc"):
        return _parse_docx(file_path)
    elif ext == ".txt":
        return _parse_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _parse_pdf(file_path: str) -> str:
    """Extract text from PDF using PyMuPDF."""
    import fitz  # PyMuPDF

    doc = fitz.open(file_path)
    text_parts: list[str] = []
    for page in doc:
        text = page.get_text()
        if text:
            text_parts.append(text)
    doc.close()
    return "\n\n".join(text_parts)


def _parse_docx(file_path: str) -> str:
    """Extract text from Word document using python-docx (paragraphs + tables)."""
    from docx import Document as DocxDocument

    doc = DocxDocument(file_path)
    text_parts: list[str] = []

    # Paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)

    # Tables — many .docx files lay out content in tables
    for table in doc.tables:
        for row in table.rows:
            row_texts: list[str] = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_texts.append(cell_text)
            if row_texts:
                text_parts.append(" | ".join(row_texts))

    # Headers & footers
    for section in doc.sections:
        for hdr in (section.header, section.footer):
            if hdr is None:
                continue
            for para in hdr.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)

    return "\n".join(text_parts)


def _parse_txt(file_path: str) -> str:
    """Read plain text file with encoding detection."""
    # Try UTF-8 first, fall back to GBK (common for Chinese docs)
    for encoding in ("utf-8", "gbk", "latin-1"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    # Last resort
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()
