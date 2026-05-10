from datetime import datetime
from typing import Annotated, Any

from beanie import Document, Indexed
from pydantic import BaseModel, Field
from pydantic.functional_validators import field_validator


class Lesson(Document):
    """Matches Mongoose Lesson collection `lessons`."""

    lessonId: Annotated[str, Indexed(unique=True)]
    title: str
    subject: str
    gradeLevel: str = "Year 1"
    arModuleId: str | None = None
    description: str = ""
    thumbnailUrl: str = ""
    estimatedDuration: int = 30
    isActive: bool = True

    class Settings:
        name = "lessons"


class Question(Document):
    """Matches Mongoose Question collection `questions`."""

    lessonId: Annotated[str, Indexed()]
    questionId: Annotated[str, Indexed(unique=True)]
    quizLevel: int
    conceptTag: str
    questionText: str
    options: list[str]
    correctAnswer: str
    shortTheoryExplanation: str
    hint: str
    order: int = 0
    source: str = "manual"

    @field_validator("options")
    @classmethod
    def options_len(cls, v: list[str]) -> list[str]:
        if not (2 <= len(v) <= 6):
            raise ValueError("A question must have 2–6 options")
        return v

    @field_validator("quizLevel")
    @classmethod
    def quiz_level(cls, v: int) -> int:
        if v not in (1, 2, 3):
            raise ValueError("quizLevel must be 1, 2, or 3")
        return v

    class Settings:
        name = "questions"


class Student(Document):
    """Matches Mongoose Student collection `students`."""

    studentId: Annotated[str, Indexed(unique=True)]
    name: str
    email: Annotated[str, Indexed(unique=True)]
    password: str
    gradeLevel: str = "Year 1"
    completedLessons: list[Any] = Field(default_factory=list)

    class Settings:
        name = "students"


class StudentResponse(Document):
    """Matches Mongoose StudentResponse collection `studentresponses`."""

    studentId: Annotated[str, Indexed()]
    lessonId: Annotated[str, Indexed()]
    questionId: str
    quizLevel: int
    conceptTag: str
    selectedAnswer: str = ""
    correctness: int  # 0 or 1
    responseTime: float
    answerChanges: float = 0
    attempts: float = 1
    detectedExpression: str = "neutral"
    learningState: str = "partial_understanding"
    hintUsed: bool = False
    sessionId: Annotated[str, Indexed()]

    @field_validator("correctness")
    @classmethod
    def corr(cls, v: int) -> int:
        if v not in (0, 1):
            raise ValueError("correctness must be 0 or 1")
        return v

    @field_validator("quizLevel")
    @classmethod
    def ql(cls, v: int) -> int:
        if v not in (1, 2, 3):
            raise ValueError("quizLevel must be 1, 2, or 3")
        return v

    class Settings:
        name = "studentresponses"


class AssessmentReport(Document):
    """Matches Mongoose AssessmentReport collection `assessmentreports`."""

    studentId: Annotated[str, Indexed()]
    lessonId: Annotated[str, Indexed()]
    sessionId: Annotated[str, Indexed(unique=True)]
    totalScore: float
    levelScores: dict[str, float] = Field(default_factory=dict)
    conceptPerformance: dict[str, float] = Field(default_factory=dict)
    mostCommonExpression: str = "neutral"
    expressionFrequency: dict[str, int] = Field(default_factory=dict)
    weakAreas: list[str] = Field(default_factory=list)
    progressSummary: str = ""
    hintUsageCount: int = 0
    learningStateDistribution: dict[str, int] = Field(default_factory=dict)
    totalTime: float = 0

    # Present on documents created with Mongoose timestamps
    createdAt: datetime | None = None
    updatedAt: datetime | None = None

    class Settings:
        name = "assessmentreports"


# Pydantic bodies (not persisted)
class RegisterBody(BaseModel):
    studentId: str
    name: str
    email: str
    password: str
    gradeLevel: str | None = None


class LoginBody(BaseModel):
    email: str
    password: str
