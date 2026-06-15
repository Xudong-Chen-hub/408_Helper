"""
Studio (multi-modal generation) API routes — mock for Phase 3.
Phase 7 will add real TTS / mindmap / PPT generation.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.models.studio_task import StudioTask
from app.models.schemas import StudioGenerateIn, StudioTaskOut, StudioTaskListOut

router = APIRouter(prefix="/api", tags=["studio"])


@router.post("/studio/generate", response_model=StudioTaskOut)
def generate_studio(body: StudioGenerateIn, db: Session = Depends(get_db)):
    """Create a Studio generation task (mock — Phase 7 will process async)."""
    task = StudioTask(
        conversation_id=body.conversation_id,
        task_type=body.task_type,
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Mock: immediately mark as done for Phase 3
    task.status = "done"
    task.output_path = f"/studio_output/{body.task_type}/mock_output"
    db.commit()
    db.refresh(task)

    return task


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
def list_studio_files(db: Session = Depends(get_db)):
    """List all generated Studio files (completed tasks)."""
    tasks = (
        db.query(StudioTask)
        .filter(StudioTask.status == "done")
        .order_by(StudioTask.created_at.desc())
        .all()
    )
    return StudioTaskListOut(
        tasks=[StudioTaskOut.model_validate(t) for t in tasks]
    )
