from celery import Celery
from app.core.config import settings
from app.core.logging import logger, timed_stage
from app.db.session import SessionLocal
from app.db.repository import update_assessment
from app.services.study_model import StudyPulseModel

celery_app = Celery("study_pulse", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(task_track_started=True, worker_prefetch_multiplier=1, task_acks_late=True)

@celery_app.task(name="assess_note")
def assess_note_task(assessment_id: str, title: str, text: str):
    model = StudyPulseModel()
    db = SessionLocal()
    try:
        update_assessment(db, assessment_id, status="processing")
        with timed_stage("full_note_assessment"):
            result = model.assess(title, text)
        update_assessment(
            db,
            assessment_id,
            status="done",
            subject=result.subject,
            difficulty=result.difficulty,
            workload_minutes=result.workload_minutes,
            keywords=result.keywords,
            quiz_items=result.quiz_items,
        )
        return {"status": "done", "assessment_id": assessment_id}
    except Exception as exc:
        logger.exception("assessment failed: %s", assessment_id)
        update_assessment(db, assessment_id, status="failed", error=str(exc))
        raise
    finally:
        db.close()
        model.unload()
