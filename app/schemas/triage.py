from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from uuid import UUID


# Type aliases
RiskLevel = Literal["low", "medium", "high"]
Gender = Literal["male", "female", "other", "prefer-not-to-say"]
QuestionType = Literal["text", "choice"]


# Request Schemas
class BasicInfoRequest(BaseModel):
    age: int = Field(..., ge=0, le=150, description="Patient age")
    gender: Gender = Field(..., description="Patient gender")
    main_symptom: str = Field(..., min_length=3, max_length=500, description="Main symptom description")


class AnswerRequest(BaseModel):
    question_id: str = Field(..., description="Question ID")
    answer: str = Field(..., min_length=1, max_length=1000, description="Answer text")


class NextQuestionRequest(BaseModel):
    session_id: UUID = Field(..., description="Triage session ID")
    answer: AnswerRequest = Field(..., description="Answer to the previous question")


# Response Schemas
class QuestionOption(BaseModel):
    id: str
    label: str
    value: str


class Question(BaseModel):
    id: str
    text: str
    type: QuestionType
    options: Optional[List[QuestionOption]] = None


class Answer(BaseModel):
    question_id: str
    question_text: str
    answer: str


class TriageResult(BaseModel):
    risk_level: RiskLevel
    confidence_score: int = Field(..., ge=0, le=100, description="Confidence score 0-100")
    explanations: List[str]


class StartTriageResponse(BaseModel):
    session_id: UUID
    first_question: Optional[Question] = None


class NextQuestionResponse(BaseModel):
    next_question: Optional[Question] = None
    is_finished: bool
    result: Optional[TriageResult] = None


class TriageResultResponse(BaseModel):
    session_id: UUID
    basic_info: BasicInfoRequest
    result: TriageResult
    answers: List[Answer]
    created_at: datetime

