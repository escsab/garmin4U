from __future__ import annotations

import re
import uuid
from datetime import datetime

from sqlmodel import Session

from app.models.entities import ChatMessage, ChatSession, CoachMemory
from app.schemas.domain import ChatMessageResponse
from app.services.ai.agents import ConversationalCoachAgent


def _ensure_chat_session(session: Session, user_id: str, session_id: str | None) -> ChatSession:
    if session_id:
        existing = session.get(ChatSession, session_id)
        if existing:
            existing.updated_at = datetime.utcnow()
            return existing

    created = ChatSession(id=str(uuid.uuid4()), user_id=user_id)
    session.add(created)
    session.flush()
    return created


def _persist_memory_if_explicit(session: Session, user_id: str, message: str) -> None:
    # Simple explicit-memory extraction. Keep deterministic and conservative.
    patterns = [
        (r"my goal is (.+)", 'goal', 'stated_goal'),
        (r"mi objetivo es (.+)", 'goal', 'stated_goal'),
        (r"i prefer (.+)", 'preference', 'stated_preference'),
        (r"prefiero (.+)", 'preference', 'stated_preference'),
        (r"i have pain in (.+)", 'injury', 'pain_note'),
        (r"tengo dolor en (.+)", 'injury', 'pain_note'),
        (r"i can train on (.+)", 'schedule', 'training_days'),
        (r"puedo entrenar (.+)", 'schedule', 'training_days'),
    ]

    normalized = message.strip().lower()
    for pattern, memory_type, memory_key in patterns:
        match = re.search(pattern, normalized)
        if not match:
            continue
        value = match.group(1).strip()
        session.add(
            CoachMemory(
                user_id=user_id,
                memory_type=memory_type,
                memory_key=memory_key,
                value={'text': value, 'source': 'chat'},
                confidence=0.75,
            )
        )


def answer_coach_chat(
    session: Session,
    user_id: str,
    message: str,
    session_id: str | None,
) -> ChatMessageResponse:
    chat_session = _ensure_chat_session(session, user_id, session_id)

    user_msg = ChatMessage(
        session_id=chat_session.id,
        user_id=user_id,
        role='user',
        content=message,
    )
    session.add(user_msg)

    _persist_memory_if_explicit(session, user_id, message)

    agent = ConversationalCoachAgent()
    result = agent.answer(session=session, user_id=user_id, message=message)

    assistant_msg = ChatMessage(
        session_id=chat_session.id,
        user_id=user_id,
        role='assistant',
        content=result.get('answer', ''),
        payload={
            'observed_facts': result.get('observed_facts', []),
            'inferred_points': result.get('inferred_points', []),
            'recommendations': result.get('recommendations', []),
            'uncertainty': result.get('uncertainty', []),
        },
    )
    session.add(assistant_msg)

    chat_session.updated_at = datetime.utcnow()

    session.commit()

    return ChatMessageResponse(
        session_id=chat_session.id,
        answer=result.get('answer', ''),
        observed_facts=result.get('observed_facts', []),
        inferred_points=result.get('inferred_points', []),
        recommendations=result.get('recommendations', []),
        uncertainty=result.get('uncertainty', []),
    )
