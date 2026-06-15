"""
SQLAlchemy ORM model for conversations.
"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from app.db.sqlite import Base
from app.models.document import _new_id, _utcnow


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=_new_id)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    title = Column(String, nullable=True)   # auto-generated or user-set
    created_at = Column(DateTime, default=_utcnow)


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=_new_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)   # user / assistant
    content = Column(String, nullable=False)
    citations = Column(String, nullable=True)  # JSON string
    created_at = Column(DateTime, default=_utcnow)
