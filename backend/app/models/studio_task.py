"""
SQLAlchemy ORM model for Studio generation tasks.
"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from app.db.sqlite import Base
from app.models.document import _new_id, _utcnow


class StudioTask(Base):
    __tablename__ = "studio_tasks"

    id = Column(String, primary_key=True, default=_new_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=True)
    task_type = Column(String, nullable=False)  # audio / mindmap / ppt
    status = Column(String, default="pending")  # pending / processing / done / error
    output_path = Column(String, nullable=True)  # path to generated file
    created_at = Column(DateTime, default=_utcnow)
