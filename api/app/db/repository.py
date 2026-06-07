from sqlalchemy import func
from sqlalchemy.orm import Session
from app.db.models import NoteAssessment


def create_assessment(db: Session, item: NoteAssessment) -> NoteAssessment:
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def get_assessment(db: Session, assessment_id: str) -> NoteAssessment | None:
    return db.get(NoteAssessment, assessment_id)

def update_assessment(db: Session, assessment_id: str, **values) -> NoteAssessment | None:
    item = db.get(NoteAssessment, assessment_id)
    if not item:
        return None
    for key, value in values.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

def recent_assessments(db: Session, limit: int = 20):
    return db.query(NoteAssessment).order_by(NoteAssessment.created_at.desc()).limit(limit).all()

def status_counts(db: Session):
    rows = db.query(NoteAssessment.status, func.count(NoteAssessment.id)).group_by(NoteAssessment.status).all()
    return {status: count for status, count in rows}
