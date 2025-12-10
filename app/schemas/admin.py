from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID

from app.schemas.triage import BasicInfoRequest, TriageResult, Answer, Question, RiskLevel


class SessionListItem(BaseModel):
    id: UUID
    age: int
    gender: str
    main_symptom: str
    risk_level: Optional[RiskLevel]
    confidence_score: Optional[float]
    created_at: datetime


class SessionsListResponse(BaseModel):
    sessions: List[SessionListItem]
    total: int
    page: int
    limit: int


class SessionDetailResponse(BaseModel):
    id: UUID
    basic_info: BasicInfoRequest
    questions: List[Question]
    answers: List[Answer]
    result: Optional[TriageResult]
    created_at: datetime

