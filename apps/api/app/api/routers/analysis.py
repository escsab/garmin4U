from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.domain import AgentReportResponse
from app.services.ai.agents import (
    HistoricalAnalysisAgent,
    HybridCoachAgent,
    RecoveryReadinessAgent,
    StrengthAnalysisAgent,
)

router = APIRouter(prefix='/coach/analysis', tags=['coach-analysis'])


@router.get('/week', response_model=AgentReportResponse)
def analyze_week(session: Session = Depends(get_session)) -> AgentReportResponse:
    today = date.today()
    start = today - timedelta(days=6)
    report = HistoricalAnalysisAgent().summarize_period(session, 'default-user', start, today)
    return AgentReportResponse(**report.__dict__)


@router.get('/month', response_model=AgentReportResponse)
def analyze_month(session: Session = Depends(get_session)) -> AgentReportResponse:
    today = date.today()
    start = today - timedelta(days=29)
    report = HistoricalAnalysisAgent().summarize_period(session, 'default-user', start, today)
    return AgentReportResponse(**report.__dict__)


@router.get('/recovery', response_model=AgentReportResponse)
def analyze_recovery(session: Session = Depends(get_session)) -> AgentReportResponse:
    report = RecoveryReadinessAgent().assess_today(session, 'default-user')
    return AgentReportResponse(**report.__dict__)


@router.get('/strength', response_model=AgentReportResponse)
def analyze_strength(session: Session = Depends(get_session)) -> AgentReportResponse:
    report = StrengthAnalysisAgent().analyze(session, 'default-user')
    return AgentReportResponse(**report.__dict__)


@router.get('/hybrid-plan', response_model=AgentReportResponse)
def analyze_hybrid_plan(session: Session = Depends(get_session)) -> AgentReportResponse:
    report = HybridCoachAgent().plan_next_sessions(session, 'default-user')
    return AgentReportResponse(**report.__dict__)
