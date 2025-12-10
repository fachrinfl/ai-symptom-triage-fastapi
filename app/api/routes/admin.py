from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from uuid import UUID
from datetime import datetime, date
from typing import Optional
import logging

from app.api.deps import get_database
from app.models.triage_session import TriageSession
from app.models.triage_answer import TriageAnswer
from app.schemas.admin import SessionsListResponse, SessionDetailResponse, SessionListItem
from app.schemas.triage import BasicInfoRequest, TriageResult, Answer, Question, QuestionOption

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/sessions", response_model=SessionsListResponse, summary="List triage sessions")
async def list_sessions(
    risk_level: Optional[str] = Query(None, description="Filter by risk level (low, medium, high)"),
    from_date: Optional[str] = Query(None, description="Filter from date (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="Filter to date (YYYY-MM-DD)"),
    search: Optional[str] = Query(None, description="Search in main symptom"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_database),
):
    """
    List triage sessions with filtering and pagination.
    
    - **risk_level**: Filter by risk level (low, medium, high)
    - **from_date**: Filter sessions from this date (YYYY-MM-DD)
    - **to_date**: Filter sessions to this date (YYYY-MM-DD)
    - **search**: Search term to match in main symptom
    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 10, max: 100)
    
    Returns a paginated list of sessions.
    """
    try:
        query = db.query(TriageSession)
        
        if risk_level:
            query = query.filter(TriageSession.risk_level == risk_level)
        
        if from_date:
            try:
                from_dt = datetime.strptime(from_date, "%Y-%m-%d")
                query = query.filter(TriageSession.created_at >= from_dt)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid from_date format. Use YYYY-MM-DD")
        
        if to_date:
            try:
                to_dt = datetime.strptime(to_date, "%Y-%m-%d")
                to_dt = to_dt.replace(hour=23, minute=59, second=59)
                query = query.filter(TriageSession.created_at <= to_dt)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid to_date format. Use YYYY-MM-DD")
        
        if search:
            query = query.filter(TriageSession.main_symptom.ilike(f"%{search}%"))
        
        total = query.count()
        
        offset = (page - 1) * limit
        sessions = query.order_by(TriageSession.created_at.desc()).offset(offset).limit(limit).all()
        
        session_items = [
            SessionListItem(
                id=session.id,
                age=session.age,
                gender=session.gender,
                main_symptom=session.main_symptom,
                risk_level=session.risk_level,
                confidence_score=session.confidence_score,
                created_at=session.created_at,
            )
            for session in sessions
        ]
        
        return SessionsListResponse(
            sessions=session_items,
            total=total,
            page=page,
            limit=limit,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing sessions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list sessions")


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse, summary="Get session details")
async def get_session_detail(
    session_id: UUID,
    db: Session = Depends(get_database),
):
    """
    Get detailed information about a specific triage session.
    
    - **session_id**: The triage session ID
    
    Returns complete session information including all questions, answers, and result.
    """
    try:
        session = db.query(TriageSession).filter(TriageSession.id == session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        answers_db = db.query(TriageAnswer).filter(
            TriageAnswer.session_id == session_id
        ).order_by(TriageAnswer.sequence_number).all()
        
        answers = [
            Answer(
                question_id=a.question_id,
                question_text=a.question_text,
                answer=a.answer
            )
            for a in answers_db
            if a.answer
        ]
        
        all_question_records = db.query(TriageAnswer).filter(
            TriageAnswer.session_id == session_id
        ).order_by(TriageAnswer.sequence_number).all()
        
        questions = []
        seen_question_ids = set()
        for a in all_question_records:
            if a.question_id not in seen_question_ids:
                seen_question_ids.add(a.question_id)
                question = Question(
                    id=a.question_id,
                    text=a.question_text,
                    type=a.question_type or "text",
                )
                if a.question_options:
                    options = []
                    for opt in a.question_options:
                        if isinstance(opt, dict):
                            options.append(QuestionOption(**opt))
                        else:
                            options.append(opt)
                    question.options = options if options else None
                questions.append(question)
        
        result = None
        if session.is_completed and session.risk_level:
            result = TriageResult(
                risk_level=session.risk_level,
                confidence_score=int(session.confidence_score) if session.confidence_score else 0,
                explanations=session.explanations or []
            )
        
        return SessionDetailResponse(
            id=session.id,
            basic_info=BasicInfoRequest(
                age=session.age,
                gender=session.gender,
                main_symptom=session.main_symptom
            ),
            questions=questions,
            answers=answers,
            result=result,
            created_at=session.created_at,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session detail: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get session details")

