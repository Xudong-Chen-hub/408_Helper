"""
Document upload, listing, and deletion API routes.
"""
import os
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.db.file_store import save_upload, delete_upload
from app.core.parser import parse_document
from app.models.document import Document, Source
from app.models.schemas import (
    DocumentOut, DocumentListOut,
    TextSourceIn, WebSearchIn, SourceOut,
)

router = APIRouter(prefix="/api", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}


@router.post("/documents/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a PDF/DOCX/TXT file, save to disk, parse text, record in DB."""
    # Validate extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Save to disk
    contents = await file.read()
    stored_path, _ = save_upload(contents, file.filename or "unknown")

    # Parse text
    try:
        text = parse_document(stored_path)
    except Exception as e:
        delete_upload(stored_path)
        raise HTTPException(status_code=422, detail=f"Failed to parse document: {e}")

    chunk_count = max(1, len(text) // 500)  # rough estimate

    # Create DB record
    doc = Document(
        filename=file.filename or "unknown",
        file_type=ext.lstrip("."),
        file_path=stored_path,
        chunk_count=chunk_count,
        status="ready",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return doc


@router.get("/documents", response_model=DocumentListOut)
def list_documents(db: Session = Depends(get_db)):
    """List all uploaded documents, newest first."""
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return DocumentListOut(
        documents=[DocumentOut.model_validate(d) for d in docs],
        total=len(docs),
    )


@router.get("/documents/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: str, db: Session = Depends(get_db)):
    """Get a single document by ID."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)):
    """Delete a document, its file, and associated DB records."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete file from disk
    if doc.file_path:
        delete_upload(doc.file_path)

    # Delete related sources
    db.query(Source).filter(Source.document_id == doc_id).delete()

    # Delete document record
    db.delete(doc)
    db.commit()

    return {"detail": "Document deleted"}


# ── Sources (manual text / web search) ──

@router.post("/sources/text", response_model=SourceOut)
def add_text_source(body: TextSourceIn, db: Session = Depends(get_db)):
    """Add a manually typed text source."""
    chunk_count = max(1, len(body.content) // 500)
    src = Source(
        source_type="manual",
        title=body.title,
        content=body.content,
        chunk_count=chunk_count,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.post("/sources/search", response_model=SourceOut)
def add_web_source(body: WebSearchIn, db: Session = Depends(get_db)):
    """Mock: simulate a web search and add result as a source."""
    # TODO Phase 5: integrate real web search (Tavily / DuckDuckGo)
    mock_content = (
        f"Web search results for: {body.query}\n\n"
        f"Mode: {body.mode} | Speed: {body.speed}\n\n"
        f"[Mock] This is simulated search result content. "
        f"Phase 5 will integrate real search APIs."
    )
    chunk_count = max(1, len(mock_content) // 500)
    src = Source(
        source_type="web_search",
        title=f"网页: {body.query[:50]}",
        content=mock_content,
        chunk_count=chunk_count,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return src
