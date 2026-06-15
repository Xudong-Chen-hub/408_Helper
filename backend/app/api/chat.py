"""
Chat (RAG Q&A) API route — mock implementation for Phase 3.
Phase 5 will add real retrieval + LLM generation.
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.models.conversation import Conversation, Message
from app.models.schemas import ChatAskIn, ChatAskOut, Citation

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat/ask", response_model=ChatAskOut)
def chat_ask(body: ChatAskIn, db: Session = Depends(get_db)):
    """Send a question and get an AI-generated answer (mock for now)."""
    # Verify conversation exists
    conv = db.query(Conversation).filter(Conversation.id == body.conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Save user message
    user_msg = Message(
        conversation_id=body.conversation_id,
        role="user",
        content=body.question,
        citations=None,
    )
    db.add(user_msg)

    # Mock answer — Phase 5 will replace with real RAG pipeline
    mock_answer = (
        f"这是对「{body.question}」的模拟回答。\n\n"
        "Phase 5 将实现完整的 RAG 流程：文档检索 → LLM 生成 → 引用标注。"
    )
    mock_citations = [
        Citation(
            chunk_id="mock-chunk-1",
            text="这是一个模拟的引用片段。Phase 5 将替换为真实的检索结果。",
            source="示例文档.pdf · 第1章",
        ),
    ]

    # Save assistant message
    assistant_msg = Message(
        conversation_id=body.conversation_id,
        role="assistant",
        content=mock_answer,
        citations=json.dumps([c.model_dump() for c in mock_citations], ensure_ascii=False),
    )
    db.add(assistant_msg)
    db.commit()

    return ChatAskOut(answer=mock_answer, citations=mock_citations)
