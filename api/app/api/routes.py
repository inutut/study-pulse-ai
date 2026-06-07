from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis import Redis
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.models import NoteAssessment
from app.db.repository import create_assessment, get_assessment, recent_assessments, status_counts
from app.db.session import get_db
from app.schemas.notes import AssessmentResult, JobCreated, NoteRequest, StatsResponse
from app.tasks import assess_note_task

router = APIRouter(prefix="/api/v1", tags=["Study Pulse"])

@router.post("/notes", response_model=JobCreated, status_code=status.HTTP_202_ACCEPTED)
def submit_note(payload: NoteRequest, db: Session = Depends(get_db)):
    assessment_id = uuid4().hex
    item = NoteAssessment(id=assessment_id, title=payload.title, source_text=payload.text, status="queued")
    create_assessment(db, item)
    task = assess_note_task.delay(assessment_id, payload.title, payload.text)
    return JobCreated(assessment_id=assessment_id, celery_task_id=task.id, status="queued")

@router.get("/notes/{assessment_id}", response_model=AssessmentResult)
def read_note_result(assessment_id: str, db: Session = Depends(get_db)):
    item = get_assessment(db, assessment_id)
    if not item:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return _to_response(item)

@router.get("/history", response_model=list[AssessmentResult])
def history(db: Session = Depends(get_db)):
    return [_to_response(item) for item in recent_assessments(db, limit=15)]

@router.get("/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db)):
    items = recent_assessments(db, limit=10)
    return StatsResponse(total_visible=len(items), status_counts=status_counts(db), last_titles=[item.title for item in items])

@router.get("/system-check")
def system_check(request: Request, db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    Redis.from_url(settings.redis_url).ping()
    model = getattr(request.app.state, "model", None)
    return {"database": "ok", "redis": "ok", "model_ready": bool(model and model.health())}

def _to_response(item: NoteAssessment) -> AssessmentResult:
    return AssessmentResult(
        assessment_id=item.id,
        title=item.title,
        status=item.status,
        subject=item.subject,
        difficulty=item.difficulty,
        workload_minutes=item.workload_minutes,
        keywords=item.keywords or [],
        quiz_items=item.quiz_items or [],
        error=item.error,
    )
