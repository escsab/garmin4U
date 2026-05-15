from __future__ import annotations

from datetime import date, timedelta

from sqlmodel import Session

from app.db.session import engine, init_db
from app.schemas.domain import StrengthSessionInput
from app.services.strength_service import import_strength_sessions
from app.services.sync_service import run_garmin_sync


def build_strength_seed(today: date) -> list[StrengthSessionInput]:
    sessions: list[StrengthSessionInput] = []
    for idx in range(0, 8):
        day = today - timedelta(days=idx * 3)
        sessions.append(
            StrengthSessionInput.model_validate(
                {
                    'source': 'seed',
                    'source_session_id': f'seed-{day.isoformat()}-a',
                    'session_date': day,
                    'duration_min': 70,
                    'focus': 'upper',
                    'rpe': 7.5,
                    'notes': 'Bench and pull emphasis',
                    'sets': [
                        {'exercise': 'bench press', 'set_index': 1, 'reps': 5, 'load_kg': 72.5, 'rir': 2},
                        {'exercise': 'bench press', 'set_index': 2, 'reps': 5, 'load_kg': 75.0, 'rir': 2},
                        {'exercise': 'pull-up', 'set_index': 1, 'reps': 8, 'load_kg': 0, 'rir': 2},
                        {'exercise': 'dips', 'set_index': 1, 'reps': 10, 'load_kg': 10, 'rir': 3},
                        {'exercise': 'biceps curl', 'set_index': 1, 'reps': 12, 'load_kg': 16, 'rir': 2},
                        {'exercise': 'core', 'set_index': 1, 'reps': 15, 'load_kg': 0, 'rir': 2},
                    ],
                }
            )
        )

        lower_day = day - timedelta(days=1)
        sessions.append(
            StrengthSessionInput.model_validate(
                {
                    'source': 'seed',
                    'source_session_id': f'seed-{lower_day.isoformat()}-b',
                    'session_date': lower_day,
                    'duration_min': 75,
                    'focus': 'lower',
                    'rpe': 7.8,
                    'notes': 'Lower-body power and posterior chain',
                    'sets': [
                        {'exercise': 'squat', 'set_index': 1, 'reps': 5, 'load_kg': 95, 'rir': 2},
                        {'exercise': 'hip thrust', 'set_index': 1, 'reps': 8, 'load_kg': 110, 'rir': 2},
                        {'exercise': 'deadlift', 'set_index': 1, 'reps': 4, 'load_kg': 120, 'rir': 2},
                        {'exercise': 'core', 'set_index': 1, 'reps': 12, 'load_kg': 0, 'rir': 2},
                    ],
                }
            )
        )
    return sessions


def main() -> None:
    init_db()
    today = date.today()

    with Session(engine) as session:
        run_garmin_sync(
            session,
            start_date=today - timedelta(days=180),
            end_date=today,
        )

    with Session(engine) as session:
        strength_payload = build_strength_seed(today)
        import_strength_sessions(session, 'default-user', strength_payload)

    print('Seed complete.')


if __name__ == '__main__':
    main()
