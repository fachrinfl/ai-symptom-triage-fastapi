import logging
from typing import Optional, List
from sqlalchemy.orm import Session
from uuid import UUID

from app.models.triage_session import TriageSession
from app.models.triage_answer import TriageAnswer
from app.schemas.triage import (
    BasicInfoRequest,
    AnswerRequest,
    Question,
    TriageResult,
    Answer,
    NextQuestionResponse,
    StartTriageResponse,
)
from app.services.openai_service import get_triage_assessment, convert_to_question

logger = logging.getLogger(__name__)


async def start_triage_session(
    db: Session,
    basic_info: BasicInfoRequest
) -> StartTriageResponse:
    """Start a new triage session and get the first question."""
    session = TriageSession(
        age=basic_info.age,
        gender=basic_info.gender,
        main_symptom=basic_info.main_symptom,
        is_completed=False,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    assessment = await get_triage_assessment(
        basic_info=basic_info,
        previous_answers=[],
        is_first_question=True
    )
    
    first_question = convert_to_question(assessment.get("next_question"))
    
    if first_question:
        question_answer = TriageAnswer(
            session_id=session.id,
            question_id=first_question.id,
            question_text=first_question.text,
            answer="",
            sequence_number=0,
            question_type=first_question.type,
            question_options=[opt.dict() for opt in first_question.options] if first_question.options else None,
        )
        db.add(question_answer)
    
    if assessment.get("risk_level"):
        session.risk_level = assessment["risk_level"]
        session.confidence_score = assessment["confidence_score"]
        session.explanations = assessment["explanations"]
    
    db.commit()
    
    return StartTriageResponse(
        session_id=session.id,
        first_question=first_question
    )


async def process_answer(
    db: Session,
    session_id: UUID,
    answer_request: AnswerRequest
) -> NextQuestionResponse:
    """Process an answer and get the next question or final result."""
    session = db.query(TriageSession).filter(TriageSession.id == session_id).first()
    if not session:
        raise ValueError(f"Session {session_id} not found")
    
    if session.is_completed:
        raise ValueError(f"Session {session_id} is already completed")
    
    previous_answers_db = db.query(TriageAnswer).filter(
        TriageAnswer.session_id == session_id
    ).order_by(TriageAnswer.sequence_number).all()
    
    previous_answers = [
        Answer(
            question_id=a.question_id,
            question_text=a.question_text,
            answer=a.answer
        )
        for a in previous_answers_db
    ]
    
    current_answer_for_context = Answer(
        question_id=answer_request.question_id,
        question_text=answer_request.question_id,
        answer=answer_request.answer
    )
    previous_answers.append(current_answer_for_context)
    
    basic_info = BasicInfoRequest(
        age=session.age,
        gender=session.gender,
        main_symptom=session.main_symptom
    )
    
    assessment = await get_triage_assessment(
        basic_info=basic_info,
        previous_answers=previous_answers,
        is_first_question=False
    )
    
    question_record = db.query(TriageAnswer).filter(
        TriageAnswer.session_id == session_id,
        TriageAnswer.question_id == answer_request.question_id,
        TriageAnswer.answer == ""
    ).first()
    
    if question_record:
        question_text = question_record.question_text
        question_type = question_record.question_type or "text"
        question_options = question_record.question_options
        question_record.answer = answer_request.answer
        question_record.sequence_number = len(previous_answers_db) + 1
        answer = question_record
    else:
        question_text = answer_request.question_id
        question_type = "text"
        question_options = None
        sequence_number = len(previous_answers_db) + 1
        answer = TriageAnswer(
            session_id=session_id,
            question_id=answer_request.question_id,
            question_text=question_text,
            answer=answer_request.answer,
            sequence_number=sequence_number,
            question_type=question_type,
            question_options=question_options,
        )
        db.add(answer)
    
    if assessment.get("next_question"):
        next_q = assessment["next_question"]
        next_question = convert_to_question(next_q)
        if next_question:
            existing = db.query(TriageAnswer).filter(
                TriageAnswer.session_id == session_id,
                TriageAnswer.question_id == next_question.id,
                TriageAnswer.answer == ""
            ).first()
            
            if not existing:
                next_question_answer = TriageAnswer(
                    session_id=session_id,
                    question_id=next_question.id,
                    question_text=next_question.text,
                    answer="",
                    sequence_number=0,
                    question_type=next_question.type,
                    question_options=[opt.dict() for opt in next_question.options] if next_question.options else None,
                )
                db.add(next_question_answer)
    
    session.risk_level = assessment["risk_level"]
    session.confidence_score = assessment["confidence_score"]
    session.explanations = assessment["explanations"]
    
    is_finished = assessment.get("is_finished", False)
    if is_finished:
        session.is_completed = True
    
    db.commit()
    
    next_question = convert_to_question(assessment.get("next_question"))
    
    result = None
    if is_finished:
        result = TriageResult(
            risk_level=assessment["risk_level"],
            confidence_score=assessment["confidence_score"],
            explanations=assessment["explanations"]
        )
    
    return NextQuestionResponse(
        next_question=next_question,
        is_finished=is_finished,
        result=result
    )


def get_triage_result(
    db: Session,
    session_id: UUID
) -> Optional[dict]:
    """Get the final triage result for a session."""
    session = db.query(TriageSession).filter(TriageSession.id == session_id).first()
    if not session:
        return None
    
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
    ]
    
    result = None
    if session.is_completed and session.risk_level:
        result = TriageResult(
            risk_level=session.risk_level,
            confidence_score=int(session.confidence_score) if session.confidence_score else 0,
            explanations=session.explanations or []
        )
    
    return {
        "session_id": session.id,
        "basic_info": BasicInfoRequest(
            age=session.age,
            gender=session.gender,
            main_symptom=session.main_symptom
        ),
        "result": result,
        "answers": answers,
        "created_at": session.created_at,
    }

