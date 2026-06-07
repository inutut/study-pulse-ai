from sqlalchemy import Column, DateTime, Integer, JSON, String, Text, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class NoteAssessment(Base):
    __tablename__ = "note_assessments"

    id = Column(String(64), primary_key=True)
    title = Column(String(160), nullable=False)
    source_text = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="queued", index=True)
    subject = Column(String(64), nullable=True)
    difficulty = Column(String(32), nullable=True)
    workload_minutes = Column(Integer, nullable=True)
    keywords = Column(JSON, nullable=True)
    quiz_items = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
