"""
Conversation management and message retrieval API routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.models.conversation import Conversation, Message
from pydantic import BaseModel, Field

from app.models.schemas import (
    ConversationCreate, ConversationOut, ConversationListOut,
    MessageOut, MessageListOut,
)


class ConversationRename(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)

router = APIRouter(prefix="/api", tags=["conversations"])


@router.post("/conversations", response_model=ConversationOut)
def create_conversation(body: ConversationCreate, db: Session = Depends(get_db)):
    """Create a new conversation for a document."""
    conv = Conversation(
        document_id=body.document_id,
        title=body.title,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.get("/conversations", response_model=ConversationListOut)
def list_conversations(doc_id: str | None = None, db: Session = Depends(get_db)):
    """List conversations, optionally filtered by document_id."""
    q = db.query(Conversation)
    if doc_id:
        q = q.filter(Conversation.document_id == doc_id)
    convs = q.order_by(Conversation.created_at.desc()).all()
    return ConversationListOut(
        conversations=[ConversationOut.model_validate(c) for c in convs]
    )


@router.get("/conversations/{conv_id}", response_model=ConversationOut)
def get_conversation(conv_id: str, db: Session = Depends(get_db)):
    """Get a single conversation by ID."""
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@router.post("/conversations/{conv_id}/rename", response_model=ConversationOut)
def rename_conversation(conv_id: str, body: ConversationRename, db: Session = Depends(get_db)):
    """Rename a conversation."""
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.title = body.title
    db.commit()
    db.refresh(conv)
    return conv


@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: str, db: Session = Depends(get_db)):
    """Delete a conversation and all its messages."""
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    db.query(Message).filter(Message.conversation_id == conv_id).delete()
    db.delete(conv)
    db.commit()
    return {"detail": "Conversation deleted"}


# ── Messages ──

@router.get("/chat/{conv_id}/messages", response_model=MessageListOut)
def get_messages(conv_id: str, db: Session = Depends(get_db)):
    """Get message history for a conversation, oldest first."""
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conv_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return MessageListOut(
        messages=[MessageOut.model_validate(m) for m in msgs]
    )
