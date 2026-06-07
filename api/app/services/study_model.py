import math
import re
from dataclasses import dataclass
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from app.core.config import settings
from app.core.exceptions import TextTooLongError
from app.core.logging import timed_stage

@dataclass
class StudyAssessment:
    subject: str
    difficulty: str
    workload_minutes: int
    keywords: list[str]
    quiz_items: list[dict[str, str]]

class StudyPulseModel:
    """Lightweight sklearn model for classifying учебные материалы.

    Модель не похожа на resume/job matching: она оценивает учебный текст,
    прогнозирует предмет и сложность, а затем формирует мини-план повторения.
    """

    def __init__(self):
        self.subject_pipe: Pipeline | None = None
        self.difficulty_pipe: Pipeline | None = None
        self.ready = False

    def load(self):
        train_texts = [
            "производная интеграл функция предел график дифференцирование",
            "матрица определитель вектор собственное значение линейное пространство",
            "вероятность выборка дисперсия гипотеза критерий пирсона распределение",
            "класс объект наследование метод интерфейс инкапсуляция python",
            "http сервер api docker контейнер nginx redis очередь",
            "нейронная сеть регрессия классификация признаки обучение модель",
            "история государство реформа культура общество источник событие",
            "экономика спрос предложение рынок издержки прибыль эластичность",
            "атом молекула реакция кислота основание валентность раствор",
            "сила энергия импульс скорость ускорение закон ньютона",
        ]
        subjects = [
            "Математический анализ", "Линейная алгебра", "Статистика", "Программирование",
            "Веб-инженерия", "Машинное обучение", "История", "Экономика", "Химия", "Физика",
        ]
        difficulty_texts = [
            "простое определение пример базовое понятие введение", "легко повторить формула пример",
            "доказательство теорема несколько шагов задача метод", "средняя сложность вычисление применение",
            "сложный вывод много условий критерий оптимизация", "экзаменационная задача комбинированный алгоритм доказательство",
        ]
        difficulties = ["easy", "easy", "medium", "medium", "hard", "hard"]

        self.subject_pipe = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
            ("clf", LogisticRegression(max_iter=500)),
        ])
        self.difficulty_pipe = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
            ("clf", LogisticRegression(max_iter=500)),
        ])
        self.subject_pipe.fit(train_texts, subjects)
        self.difficulty_pipe.fit(difficulty_texts, difficulties)
        self.ready = True

    def unload(self):
        self.subject_pipe = None
        self.difficulty_pipe = None
        self.ready = False

    def health(self) -> bool:
        return self.ready and self.subject_pipe is not None and self.difficulty_pipe is not None

    def assess(self, title: str, text: str) -> StudyAssessment:
        if len(text) > settings.model_max_chars:
            raise TextTooLongError(f"Текст длиннее лимита {settings.model_max_chars} символов")
        if not self.health():
            self.load()

        with timed_stage("subject_prediction"):
            subject = str(self.subject_pipe.predict([text])[0])
        with timed_stage("difficulty_prediction"):
            difficulty = str(self.difficulty_pipe.predict([text])[0])
        keywords = self._extract_keywords(text)
        workload_minutes = self._estimate_workload(text, difficulty)
        quiz_items = self._make_quiz(title, subject, keywords, difficulty)
        return StudyAssessment(subject, difficulty, workload_minutes, keywords, quiz_items)

    def _extract_keywords(self, text: str) -> list[str]:
        words = re.findall(r"[A-Za-zА-Яа-яЁё]{4,}", text.lower())
        stop = {"который", "которая", "например", "также", "если", "можно", "нужно", "через", "после", "перед", "этого"}
        freq: dict[str, int] = {}
        for word in words:
            if word not in stop:
                freq[word] = freq.get(word, 0) + 1
        return [word for word, _ in sorted(freq.items(), key=lambda x: (-x[1], x[0]))[:8]]

    def _estimate_workload(self, text: str, difficulty: str) -> int:
        words_count = len(text.split())
        base = max(10, math.ceil(words_count / 6))
        multiplier = {"easy": 1.0, "medium": 1.5, "hard": 2.2}.get(difficulty, 1.3)
        return min(90, int(base * multiplier))

    def _make_quiz(self, title: str, subject: str, keywords: list[str], difficulty: str) -> list[dict[str, str]]:
        main = ", ".join(keywords[:3]) if keywords else "ключевые понятия"
        return [
            {"question": f"К какому разделу относится материал «{title}»?", "expected_answer": subject},
            {"question": f"Объясните связь терминов: {main}.", "expected_answer": "Нужно дать связное объяснение по конспекту."},
            {"question": "Какой тип задачи стоит решить для закрепления?", "expected_answer": f"Задача уровня {difficulty} по теме {subject}."},
        ]
