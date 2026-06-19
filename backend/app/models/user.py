"""
SQLAlchemy ORM model for users.
"""
from sqlalchemy import Column, String, DateTime
from app.db.sqlite import Base
from app.models.document import _new_id, _utcnow


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=_new_id)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=_utcnow)
