"""
Document upload, listing, and deletion API routes.
"""
import os
from pydantic import BaseModel, Field
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.db.file_store import save_upload, delete_upload
from app.core.parser import parse_document
from app.services.rag_service import index_document
from app.models.document import Document, Source
from app.models.conversation import Conversation, Message
from app.api.auth import get_current_user_id
from app.models.schemas import (
    DocumentOut, DocumentListOut,
    TextSourceIn, WebSearchIn, SourceOut, SourceListOut,
)

router = APIRouter(prefix="/api", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}


@router.post("/documents/create", response_model=DocumentOut)
def create_document(
    body: dict,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Create an empty document (no file) as a notebook placeholder."""
    title = (body.get("title") or "").strip() or "未命名的笔记"
    doc = Document(
        user_id=user_id,
        filename=title,
        file_type=None,
        file_path=None,
        chunk_count=0,
        status="empty",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/documents/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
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

    # Create DB record first (need doc.id for indexing)
    doc = Document(
        user_id=user_id,
        filename=file.filename or "unknown",
        file_type=ext.lstrip("."),
        file_path=stored_path,
        chunk_count=0,
        status="processing",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Index: chunk + embed + store in ChromaDB
    try:
        chunk_count = index_document(doc.id, text)
        doc.chunk_count = chunk_count
        doc.status = "ready"
    except Exception as e:
        doc.status = "error"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to index document: {e}")
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return doc


@router.get("/documents", response_model=DocumentListOut)
def list_documents(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List documents owned by current user, newest first."""
    docs = db.query(Document).filter(Document.user_id == user_id).order_by(Document.created_at.desc()).all()

    # Count conversations & messages per document
    doc_ids = [d.id for d in docs]
    conv_counts: dict[str, int] = {}
    msg_counts: dict[str, int] = {}
    if doc_ids:
        from sqlalchemy import func
        # Conversation count
        rows = (
            db.query(Conversation.document_id, func.count(Conversation.id))
            .filter(Conversation.document_id.in_(doc_ids))
            .group_by(Conversation.document_id)
            .all()
        )
        conv_counts = {r[0]: r[1] for r in rows}
        # Message count (across all conversations of each document)
        msg_rows = (
            db.query(Conversation.document_id, func.count(Message.id))
            .join(Message, Message.conversation_id == Conversation.id)
            .filter(Conversation.document_id.in_(doc_ids))
            .group_by(Conversation.document_id)
            .all()
        )
        msg_counts = {r[0]: r[1] for r in msg_rows}

    result = []
    for d in docs:
        out = DocumentOut.model_validate(d)
        out.conversation_count = conv_counts.get(d.id, 0)
        out.message_count = msg_counts.get(d.id, 0)
        result.append(out)

    return DocumentListOut(documents=result, total=len(result))


@router.get("/documents/{doc_id}")
def get_document(doc_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """Get a single document by ID (own documents only), including its sources."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    result = DocumentOut.model_validate(doc)
    # Attach associated sources
    srcs = db.query(Source).filter(Source.document_id == doc_id).order_by(Source.created_at.desc()).all()
    result.sources = [SourceOut.model_validate(s) for s in srcs]
    return result


class DocumentRename(BaseModel):
    filename: str = Field(..., min_length=1, max_length=200)


@router.patch("/documents/{doc_id}", response_model=DocumentOut)
def rename_document(doc_id: str, body: DocumentRename, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """Rename a document (update its filename)."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.filename = body.filename.strip()
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """Delete own document, its file, and associated DB records."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user_id).first()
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
    """Add a manually typed text source and index it for RAG."""
    chunk_count = max(1, len(body.content) // 500)
    src = Source(
        document_id=body.document_id,
        source_type="manual",
        title=body.title,
        content=body.content,
        chunk_count=chunk_count,
    )
    db.add(src)
    db.commit()
    db.refresh(src)

    # Index into ChromaDB so the LLM can retrieve this content
    if body.document_id and body.content.strip():
        from app.services.rag_service import append_to_index
        try:
            added = append_to_index(body.document_id, body.content, label=body.title)
            src.chunk_count = added
            db.commit()
            db.refresh(src)
        except Exception:
            pass  # Indexing is best-effort; the source record is already saved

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
        document_id=body.document_id,
        source_type="web_search",
        title=f"网页: {body.query[:50]}",
        content=mock_content,
        chunk_count=chunk_count,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.get("/sources")
def list_sources(document_id: str | None = None, db: Session = Depends(get_db)):
    """List sources, optionally filtered by document_id."""
    q = db.query(Source)
    if document_id:
        q = q.filter(Source.document_id == document_id)
    srcs = q.order_by(Source.created_at.desc()).all()
    return {"sources": [SourceOut.model_validate(s).model_dump() for s in srcs]}
