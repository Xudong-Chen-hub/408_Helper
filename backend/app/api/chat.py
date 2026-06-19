"""
Chat (RAG Q&A) API — real RAG pipeline with SSE streaming.
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.models.conversation import Conversation, Message
from app.services.rag_service import rag_ask, rag_ask_stream

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat/ask")
def chat_ask_stream(body: dict, db: Session = Depends(get_db)):
    """
    Send a question and get a streaming RAG-generated answer via SSE.
    Request body: { conversation_id, question }
    """
    conversation_id = body.get("conversation_id", "")
    question = body.get("question", "").strip()

    if not conversation_id or not question:
        raise HTTPException(status_code=400, detail="conversation_id and question are required")

    # Verify conversation
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    doc_id = conv.document_id

    # Save user message
    user_msg = Message(
        conversation_id=conversation_id,
        role="user",
        content=question,
        citations=None,
    )
    db.add(user_msg)
    db.commit()

    # Auto-title: use first question as conversation title
    if not conv.title or conv.title == "":
        conv.title = question[:40] + ("..." if len(question) > 40 else "")
        db.commit()

    # Load recent history (last 10 messages)
    history_msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(10)
        .all()
    )
    history = [
        {"role": m.role, "content": m.content}
        for m in reversed(history_msgs)
    ]

    def generate():
        full_answer = ""
        citations_data = []

        try:
            for event in rag_ask_stream(doc_id, question, history):
                if event["type"] == "chunk":
                    full_answer += event["content"]
                    yield f"data: {json.dumps({'type': 'chunk', 'content': event['content']}, ensure_ascii=False)}\n\n"
                elif event["type"] == "citations":
                    citations_data = event["data"]
                    yield f"data: {json.dumps({'type': 'citations', 'data': citations_data}, ensure_ascii=False)}\n\n"
        except Exception as e:
            error_msg = f"生成回答时出错: {str(e)}"
            full_answer = error_msg
            yield f"data: {json.dumps({'type': 'chunk', 'content': error_msg}, ensure_ascii=False)}\n\n"

        # Save assistant message after stream completes
        assistant_msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_answer,
            citations=json.dumps(citations_data, ensure_ascii=False) if citations_data else None,
        )
        db.add(assistant_msg)
        db.commit()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/ask-sync")
def chat_ask_sync(body: dict, db: Session = Depends(get_db)):
    """Non-streaming RAG ask (useful for testing)."""
    conversation_id = body.get("conversation_id", "")
    question = body.get("question", "").strip()

    if not conversation_id or not question:
        raise HTTPException(status_code=400, detail="conversation_id and question are required")

    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Save user message
    user_msg = Message(conversation_id=conversation_id, role="user", content=question)
    db.add(user_msg)
    db.commit()

    # Auto-title
    if not conv.title or conv.title == "":
        conv.title = question[:40] + ("..." if len(question) > 40 else "")
        db.commit()

    # Load history
    history_msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc()).limit(10).all()
    )
    history = [{"role": m.role, "content": m.content} for m in reversed(history_msgs)]

    answer, citations = rag_ask(conv.document_id, question, history)

    # Save assistant message
    assistant_msg = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=answer,
        citations=json.dumps(citations, ensure_ascii=False) if citations else None,
    )
    db.add(assistant_msg)
    db.commit()

    return {"answer": answer, "citations": citations}
