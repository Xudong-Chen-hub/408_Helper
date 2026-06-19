"""
Studio (multi-modal generation) API routes.
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.models.studio_task import StudioTask
from app.models.conversation import Conversation, Message
from app.models.document import Document
from app.models.schemas import StudioGenerateIn, StudioTaskOut, StudioTaskListOut

router = APIRouter(prefix="/api", tags=["studio"])


@router.post("/studio/generate", response_model=StudioTaskOut)
def generate_studio(body: StudioGenerateIn, db: Session = Depends(get_db)):
    """Create a Studio generation task and process it."""
    # Resolve conversation_id: use provided, or find first for the document
    conv_id = body.conversation_id
    if not conv_id and body.document_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.document_id == body.document_id)
            .order_by(Conversation.created_at.desc())
            .first()
        )
        if conv:
            conv_id = conv.id

    task = StudioTask(
        conversation_id=conv_id,
        task_type=body.task_type,
        status="processing",
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    try:
        if body.task_type == "mindmap":
            _generate_mindmap(task, db)
        elif body.task_type == "audio":
            _generate_audio(task, db)
        else:
            # PPT — mock for now
            task.status = "done"
            task.output_path = f"/studio_output/{body.task_type}/mock_output"
            db.commit()
            db.refresh(task)
    except Exception as e:
        task.status = "error"
        task.output_path = str(e)
        db.commit()
        db.refresh(task)

    return task


def _generate_mindmap(task: StudioTask, db: Session):
    """Generate a mind map from conversation + document context."""
    from app.core.mindmap import generate_mindmap, validate_mindmap

    if not task.conversation_id:
        raise ValueError("没有找到关联的对话")

    combined_text = _gather_studio_text(task, db)

    if not combined_text.strip():
        raise ValueError("没有可用于生成思维导图的内容。请先上传文档并进行对话。")

    tree = generate_mindmap(combined_text)
    tree = validate_mindmap(tree)

    task.output_path = json.dumps(tree, ensure_ascii=False)
    task.status = "done"
    db.commit()
    db.refresh(task)


def _gather_studio_text(task: StudioTask, db: Session) -> str:
    """Gather document text and conversation messages for Studio generation."""
    text_parts: list[str] = []

    conv = db.query(Conversation).filter(
        Conversation.id == task.conversation_id
    ).first()
    if not conv:
        return ""

    # Document text
    doc = db.query(Document).filter(Document.id == conv.document_id).first()
    if doc and doc.file_path:
        try:
            from app.core.parser import parse_document
            doc_text = parse_document(doc.file_path)
            if doc_text.strip():
                text_parts.append(doc_text)
        except Exception:
            pass

    # Conversation messages
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == task.conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    for m in msgs:
        role_label = "用户" if m.role == "user" else "AI"
        text_parts.append(f"[{role_label}]: {m.content}")

    return "\n\n".join(text_parts)


def _generate_audio(task: StudioTask, db: Session):
    """Generate a podcast audio file from conversation + document context."""
    from app.core.audio import generate_podcast_script, synthesize_audio

    combined_text = _gather_studio_text(task, db)
    if not combined_text.strip():
        raise ValueError("没有可用于生成音频的内容。请先上传文档并进行对话。")

    # 1. Generate podcast script via DeepSeek
    script = generate_podcast_script(combined_text)

    # 2. Synthesize audio via Edge TTS
    audio_url = synthesize_audio(script)

    task.output_path = audio_url
    task.status = "done"
    db.commit()
    db.refresh(task)


@router.get("/studio/tasks", response_model=StudioTaskListOut)
def list_studio_tasks(conv_id: str | None = None, db: Session = Depends(get_db)):
    """List Studio tasks, optionally filtered by conversation."""
    q = db.query(StudioTask)
    if conv_id:
        q = q.filter(StudioTask.conversation_id == conv_id)
    tasks = q.order_by(StudioTask.created_at.desc()).all()
    return StudioTaskListOut(
        tasks=[StudioTaskOut.model_validate(t) for t in tasks]
    )


@router.get("/studio/files", response_model=StudioTaskListOut)
def list_studio_files(document_id: str | None = None, db: Session = Depends(get_db)):
    """List generated Studio files, optionally filtered by document."""
    q = db.query(StudioTask).filter(StudioTask.status == "done")
    if document_id:
        # StudioTask is linked to a conversation, which is linked to a document
        q = q.join(Conversation, StudioTask.conversation_id == Conversation.id)\
             .filter(Conversation.document_id == document_id)
    tasks = q.order_by(StudioTask.created_at.desc()).all()
    return StudioTaskListOut(
        tasks=[StudioTaskOut.model_validate(t) for t in tasks]
    )


@router.delete("/studio/tasks/{task_id}")
def delete_studio_task(task_id: str, db: Session = Depends(get_db)):
    """Delete a Studio task and its associated output file."""
    import os
    task = db.query(StudioTask).filter(StudioTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    # Delete output file if it exists on disk
    if task.output_path:
        # output_path could be a JSON string (mindmap) or a file path (audio)
        audio_path = os.path.join(
            os.path.dirname(__file__), "..", "..", task.output_path.lstrip("/")
        ) if task.output_path.startswith("/static/") else None
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)
    db.delete(task)
    db.commit()
    return {"detail": "Task deleted"}
