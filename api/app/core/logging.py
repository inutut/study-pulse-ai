import logging
import time
from contextlib import contextmanager
from app.core.config import settings

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("study_pulse")

@contextmanager
def timed_stage(name: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        logger.info("stage=%s duration_ms=%.2f", name, (time.perf_counter() - start) * 1000)
