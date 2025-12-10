import json
import logging
from typing import List, Optional, Dict, Any
from openai import OpenAI
from app.core.config import get_settings
from app.schemas.triage import Question, QuestionOption, TriageResult, RiskLevel, BasicInfoRequest, Answer

logger = logging.getLogger(__name__)

_client: Optional[OpenAI] = None


def get_openai_client() -> OpenAI:
    """Get or create OpenAI client instance."""
    global _client
    if _client is None:
        try:
            settings = get_settings()
            _client = OpenAI(api_key=settings.openai_api_key)
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            raise
    return _client

SYSTEM_PROMPT = """You are a medical triage assistant. Your role is to:
1. Ask adaptive follow-up questions based on patient symptoms and previous answers
2. Assess the risk level (low, medium, or high) based on the information provided
3. Provide a confidence score (0-100) for your assessment
4. Generate explanation tags that summarize key factors

You must respond ONLY with valid JSON in this exact format:
{
  "next_question": {
    "id": "q_X",
    "text": "Question text here",
    "type": "text" or "choice",
    "options": [{"id": "opt_1", "label": "Option 1", "value": "value1"}, ...] (only if type is "choice")
  } OR null if triage is complete,
  "is_finished": true or false,
  "risk_level": "low" or "medium" or "high",
  "confidence_score": 0-100,
  "explanations": ["explanation1", "explanation2", ...]
}

Important rules:
- If you need more information, provide a next_question and set is_finished to false
- If you have enough information to make a triage decision, set next_question to null and is_finished to true
- Risk level must be one of: low, medium, high
- Confidence score must be between 0 and 100
- Keep questions concise and medically relevant
- For choice questions, provide 2-5 options
- Always provide at least one explanation tag"""


def build_user_prompt(
    basic_info: BasicInfoRequest,
    previous_answers: List[Answer],
    is_first_question: bool = False
) -> str:
    """Build the user prompt for OpenAI."""
    prompt = f"""Patient Information:
- Age: {basic_info.age}
- Gender: {basic_info.gender}
- Main Symptom: {basic_info.main_symptom}

"""
    
    if is_first_question:
        prompt += "This is the first question. Please ask a relevant follow-up question to assess the symptom.\n"
    else:
        prompt += "Previous Questions and Answers:\n"
        for idx, answer in enumerate(previous_answers, 1):
            prompt += f"{idx}. Q: {answer.question_text}\n   A: {answer.answer}\n"
        prompt += "\nBased on the information above, please provide:\n"
        prompt += "1. Next question (if more information needed) OR indicate completion\n"
        prompt += "2. Current risk assessment (low/medium/high)\n"
        prompt += "3. Confidence score (0-100)\n"
        prompt += "4. Explanation tags (array of strings)\n"
    
    return prompt


def parse_openai_response(response_text: str) -> Dict[str, Any]:
    """Parse OpenAI response and extract structured data."""
    try:
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        
        data = json.loads(response_text)
        
        risk_level = data.get("risk_level", "low").lower()
        if risk_level not in ["low", "medium", "high"]:
            risk_level = "low"
        
        confidence_score = data.get("confidence_score", 50)
        confidence_score = max(0, min(100, int(confidence_score)))
        
        explanations = data.get("explanations", [])
        if not isinstance(explanations, list):
            explanations = []
        
        is_finished = data.get("is_finished", False)
        next_question_data = data.get("next_question")
        
        result = {
            "risk_level": risk_level,
            "confidence_score": confidence_score,
            "explanations": explanations,
            "is_finished": is_finished,
            "next_question": next_question_data,
        }
        
        return result
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse OpenAI response as JSON: {e}")
        logger.error(f"Response text: {response_text}")
        return {
            "risk_level": "low",
            "confidence_score": 50,
            "explanations": ["Unable to parse AI response"],
            "is_finished": False,
            "next_question": None,
        }
    except Exception as e:
        logger.error(f"Error parsing OpenAI response: {e}")
        return {
            "risk_level": "low",
            "confidence_score": 50,
            "explanations": ["Error processing AI response"],
            "is_finished": False,
            "next_question": None,
        }


async def get_triage_assessment(
    basic_info: BasicInfoRequest,
    previous_answers: List[Answer],
    is_first_question: bool = False
) -> Dict[str, Any]:
    """Get triage assessment from OpenAI."""
    try:
        user_prompt = build_user_prompt(basic_info, previous_answers, is_first_question)
        
        client = get_openai_client()
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=1000,
            response_format={"type": "json_object"} if not is_first_question else None,
        )
        
        response_text = response.choices[0].message.content
        
        parsed = parse_openai_response(response_text)
        return parsed
        
    except Exception as e:
        logger.error(f"Error calling OpenAI API: {e}", exc_info=True)
        return {
            "risk_level": "low",
            "confidence_score": 50,
            "explanations": ["Error connecting to AI service"],
            "is_finished": False,
            "next_question": None,
        }


def convert_to_question(question_data: Optional[Dict[str, Any]]) -> Optional[Question]:
    """Convert OpenAI question data to Question schema."""
    if not question_data:
        return None
    
    try:
        question = Question(
            id=question_data.get("id", "q_unknown"),
            text=question_data.get("text", ""),
            type=question_data.get("type", "text"),
        )
        
        if question.type == "choice" and "options" in question_data:
            options = []
            for opt in question_data["options"]:
                options.append(QuestionOption(
                    id=opt.get("id", ""),
                    label=opt.get("label", ""),
                    value=opt.get("value", "")
                ))
            question.options = options
        
        return question
    except Exception as e:
        logger.error(f"Error converting question data: {e}")
        return None

