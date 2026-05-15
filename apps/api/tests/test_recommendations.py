from __future__ import annotations

from datetime import date, timedelta

from sqlmodel import Session, SQLModel, create_engine

from app.models.entities import DailyHealth, DerivedMetric, SleepSummary, TrainingReadiness
from app.services.recommendation_service import build_recommendation


def test_build_recommendation_response() -> None:
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)

    today = date.today()

    with Session(engine) as session:
        for i in range(0, 7):
            d = today - timedelta(days=i)
            session.add(SleepSummary(user_id='default-user', date=d, sleep_duration_min=410, sleep_score=75))
            session.add(DailyHealth(user_id='default-user', date=d, resting_hr=50, hrv=56))
            session.add(
                DerivedMetric(
                    user_id='default-user',
                    date=d,
                    metric_key='total_load',
                    metric_value=110,
                    metric_unit='load',
                    modality='mixed',
                    window='daily',
                )
            )
        session.add(
            DerivedMetric(
                user_id='default-user',
                date=today,
                metric_key='acute_chronic_ratio',
                metric_value=1.08,
                metric_unit='ratio',
                modality='running',
                window='rolling',
            )
        )
        session.add(TrainingReadiness(user_id='default-user', date=today, readiness_score=78))
        session.commit()

        result = build_recommendation(session)

    assert result.today
    assert result.tomorrow
    assert len(result.weekly_focus) >= 1
    assert len(result.rationale) >= 1
