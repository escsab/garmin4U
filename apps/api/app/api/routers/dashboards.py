from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.domain import (
    CorrelationsResponse,
    HealthDashboardResponse,
    HomeOverviewResponse,
    PerformanceDashboardResponse,
    RunningDashboardResponse,
    StrengthDashboardResponse,
    TodayDashboardResponse,
    TimelineResponse,
)
from app.services.dashboard_service import (
    get_correlations,
    get_health_dashboard,
    get_home_overview,
    get_performance_dashboard,
    get_running_dashboard,
    get_strength_dashboard,
    get_today_dashboard,
    get_timeline,
)

router = APIRouter(prefix='/dashboard', tags=['dashboard'])


@router.get('/home', response_model=HomeOverviewResponse)
def home_overview(session: Session = Depends(get_session)) -> HomeOverviewResponse:
    return get_home_overview(session)


@router.get('/today', response_model=TodayDashboardResponse)
def today_dashboard(session: Session = Depends(get_session)) -> TodayDashboardResponse:
    return get_today_dashboard(session)


@router.get('/health', response_model=HealthDashboardResponse)
def health_dashboard(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> HealthDashboardResponse:
    return get_health_dashboard(session, start_date=start_date, end_date=end_date)


@router.get('/performance', response_model=PerformanceDashboardResponse)
def performance_dashboard(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> PerformanceDashboardResponse:
    return get_performance_dashboard(session, start_date=start_date, end_date=end_date)


@router.get('/running', response_model=RunningDashboardResponse)
def running_dashboard(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> RunningDashboardResponse:
    return get_running_dashboard(session, start_date=start_date, end_date=end_date)


@router.get('/strength', response_model=StrengthDashboardResponse)
def strength_dashboard(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> StrengthDashboardResponse:
    return get_strength_dashboard(session, start_date=start_date, end_date=end_date)


@router.get('/correlations', response_model=CorrelationsResponse)
def correlations_dashboard(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> CorrelationsResponse:
    return get_correlations(session, start_date=start_date, end_date=end_date)


@router.get('/timeline', response_model=TimelineResponse)
def timeline_dashboard(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    session: Session = Depends(get_session),
) -> TimelineResponse:
    return get_timeline(session, start_date=start_date, end_date=end_date)
