from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from redis import Redis
from sqlalchemy import text
from app.api.routes import router
from app.core.config import settings
from app.core.exceptions import StudyPulseError, study_pulse_error_handler
from app.core.logging import logger
from app.db.session import SessionLocal
from app.services.study_model import StudyPulseModel

@asynccontextmanager
async def lifespan(app: FastAPI):
    model = StudyPulseModel()
    model.load()
    app.state.model = model
    logger.info("study model loaded")
    yield
    model.unload()
    logger.info("study model unloaded")

app = FastAPI(title="Study Pulse AI", version="1.0.0", lifespan=lifespan)
app.add_exception_handler(StudyPulseError, study_pulse_error_handler)
app.include_router(router)
Instrumentator().instrument(app).expose(app, endpoint="/metrics")

@app.get("/health")
def health():
    payload = {"api": True, "database": False, "redis": False, "model": False}
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        payload["database"] = True
    except Exception as exc:
        payload["database_error"] = str(exc)
    try:
        Redis.from_url(settings.redis_url).ping()
        payload["redis"] = True
    except Exception as exc:
        payload["redis_error"] = str(exc)
    model = getattr(app.state, "model", None)
    payload["model"] = bool(model and model.health())
    status = 200 if all(payload[k] for k in ("api", "database", "redis", "model")) else 503
    return JSONResponse(status_code=status, content=payload)
