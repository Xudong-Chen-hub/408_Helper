"""
SQLAlchemy ORM model for documents.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, Text
from app.db.sqlite import Base


def _new_id() -> str:
    return uuid.uuid4().hex


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=_new_id)
    user_id = Column(String, nullable=False, default="")  # FK to users.id
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=True)   # pdf / txt / docx
    file_path = Column(String, nullable=True)   # server storage path
    chunk_count = Column(Integer, default=0)
    status = Column(String, default="processing")  # processing / ready / error
    created_at = Column(DateTime, default=_utcnow)


class Source(Base):
    """Manual text or web-search sources (non-file)."""
    __tablename__ = "sources"

    id = Column(String, primary_key=True, default=_new_id)
    document_id = Column(String, nullable=True)  # FK to documents.id (optional)
    source_type = Column(String, nullable=False)  # manual / web_search
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=_utcnow)
