from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class TriageSession(Base):
    __tablename__ = "triage_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    age = Column(Integer, nullable=False)
    gender = Column(String(50), nullable=False)
    main_symptom = Column(String(500), nullable=False)
    risk_level = Column(String(20), nullable=True)
    confidence_score = Column(Float, nullable=True)
    explanations = Column(JSONB, nullable=True)
    is_completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    answers = relationship("TriageAnswer", back_populates="session", cascade="all, delete-orphan")

