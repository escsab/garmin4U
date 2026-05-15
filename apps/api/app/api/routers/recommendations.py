from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.domain import MicrocycleResponse, RecommendationResponse
from app.services.recommendation_service import build_hybrid_microcycle, build_recommendation

router = APIRouter(prefix='/coach', tags=['coach'])


@router.get('/recommendations', response_model=RecommendationResponse)
def get_recommendations(session: Session = Depends(get_session)) -> RecommendationResponse:
    return build_recommendation(session, user_id='default-user')


@router.get('/microcycle', response_model=MicrocycleResponse)
def get_microcycle(session: Session = Depends(get_session)) -> MicrocycleResponse:
    return build_hybrid_microcycle(session, user_id='default-user')
