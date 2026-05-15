from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.domain import ChatMessageInput, ChatMessageResponse
from app.services.ai.chat_service import answer_coach_chat

router = APIRouter(prefix='/coach', tags=['coach'])


@router.post('/chat', response_model=ChatMessageResponse)
def coach_chat(payload: ChatMessageInput, session: Session = Depends(get_session)) -> ChatMessageResponse:
    return answer_coach_chat(
        session=session,
        user_id='default-user',
        message=payload.message,
        session_id=payload.session_id,
    )
