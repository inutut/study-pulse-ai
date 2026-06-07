from pydantic import BaseModel, Field, field_validator
from typing import Literal

class NoteRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=160, examples=["Интегралы и методы вычисления"])
    text: str = Field(..., min_length=80, max_length=3500, description="Фрагмент конспекта или учебного материала")
    target_exam_date: str | None = Field(None, description="Необязательная дата экзамена в формате YYYY-MM-DD")

    @field_validator("text")
    @classmethod
    def reject_empty_words(cls, value: str):
        if len(value.split()) < 12:
            raise ValueError("Нужно передать связный учебный текст, а не набор отдельных слов")
        return value

class JobCreated(BaseModel):
    assessment_id: str
    celery_task_id: str
    status: Literal["queued"]

class QuizItem(BaseModel):
    question: str
    expected_answer: str

class AssessmentResult(BaseModel):
    assessment_id: str
    title: str
    status: str
    subject: str | None = None
    difficulty: str | None = None
    workload_minutes: int | None = None
    keywords: list[str] | None = None
    quiz_items: list[QuizItem] | None = None
    error: str | None = None

class StatsResponse(BaseModel):
    total_visible: int
    status_counts: dict[str, int]
    last_titles: list[str]
