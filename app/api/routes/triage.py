from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
import logging

from app.api.deps import get_database
from app.schemas.triage import (
    BasicInfoRequest,
    NextQuestionRequest,
    StartTriageResponse,
    NextQuestionResponse,
    TriageResultResponse,
)
from app.services.triage_engine import (
    start_triage_session,
    process_answer,
    get_triage_result,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/triage", tags=["triage"])


@router.post("/start", response_model=StartTriageResponse, summary="Start a new triage session")
async def start_triage(
    basic_info: BasicInfoRequest,
    db: Session = Depends(get_database),
):
    """
    Start a new triage session.
    
    - **age**: Patient age (0-150)
    - **gender**: Patient gender (male, female, other, prefer-not-to-say)
    - **main_symptom**: Description of the main symptom
    
    Returns a session ID and the first question to ask.
    """
    try:
        response = await start_triage_session(db, basic_info)
        return response
    except Exception as e:
        logger.error(f"Error starting triage session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to start triage session")


@router.post("/next-question", response_model=NextQuestionResponse, summary="Submit answer and get next question")
async def next_question(
    request: NextQuestionRequest,
    db: Session = Depends(get_database),
):
    """
    Submit an answer to a question and get the next question or final result.
    
    - **session_id**: The triage session ID
    - **answer**: The answer object containing question_id and answer text
    
    Returns either:
    - Next question if more information is needed
    - Final triage result if assessment is complete
    """
    try:
        response = await process_answer(db, request.session_id, request.answer)
        return response
    except ValueError as e:
        logger.warning(f"Invalid request: {e}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing answer: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to process answer")


@router.get("/result", response_model=TriageResultResponse, summary="Get triage result")
async def get_result(
    session_id: UUID = Query(..., description="Triage session ID"),
    db: Session = Depends(get_database),
):
    """
    Get the final triage result for a completed session.
    
    - **session_id**: The triage session ID (query parameter)
    
    Returns the complete session information including all answers and final result.
    """
    try:
        result = get_triage_result(db, session_id)
        if not result:
            raise HTTPException(status_code=404, detail="Session not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting triage result: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get triage result")

