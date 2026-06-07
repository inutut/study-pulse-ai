from fastapi import Request
from fastapi.responses import JSONResponse

class StudyPulseError(Exception):
    status_code = 400
    code = "study_pulse_error"

    def __init__(self, message: str):
        self.message = message

class TextTooLongError(StudyPulseError):
    status_code = 413
    code = "text_too_long"

async def study_pulse_error_handler(request: Request, exc: StudyPulseError):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": exc.message})
