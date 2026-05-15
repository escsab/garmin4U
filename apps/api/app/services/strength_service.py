from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime

from sqlmodel import Session, select

from app.models.entities import StrengthSession, StrengthSet, TimelineEvent
from app.schemas.domain import StrengthSessionInput
from app.services.derived_metrics_service import recalculate_metrics


def _upsert_strength_session(session: Session, user_id: str, payload: StrengthSessionInput) -> StrengthSession:
    existing = session.exec(
        select(StrengthSession).where(
            StrengthSession.user_id == user_id,
            StrengthSession.source == payload.source,
            StrengthSession.source_session_id == payload.source_session_id,
        )
    ).first()

    if existing:
        existing.session_date = payload.session_date
        existing.started_at = payload.started_at
        existing.duration_min = payload.duration_min
        existing.focus = payload.focus
        existing.rpe = payload.rpe
        existing.notes = payload.notes
        existing_sets = session.exec(select(StrengthSet).where(StrengthSet.session_id == existing.id)).all()
        for old_set in existing_sets:
            session.delete(old_set)
        target = existing
    else:
        target = StrengthSession(
            user_id=user_id,
            source=payload.source,
            source_session_id=payload.source_session_id,
            session_date=payload.session_date,
            started_at=payload.started_at,
            duration_min=payload.duration_min,
            focus=payload.focus,
            rpe=payload.rpe,
            notes=payload.notes,
        )
        session.add(target)
        session.flush()

    for set_payload in payload.sets:
        session.add(
            StrengthSet(
                session_id=target.id,
                exercise=set_payload.exercise,
                set_index=set_payload.set_index,
                reps=set_payload.reps,
                load_kg=set_payload.load_kg,
                rir=set_payload.rir,
                is_assisted=set_payload.is_assisted,
                assistance_kg=set_payload.assistance_kg,
                notes=set_payload.notes,
            )
        )

    return target


def _append_timeline_event(session: Session, user_id: str, session_row: StrengthSession) -> None:
    session.add(
        TimelineEvent(
            user_id=user_id,
            event_time=(
                session_row.started_at
                if session_row.started_at is not None
                else datetime.combine(session_row.session_date, datetime.min.time())
            ),
            event_type='strength',
            title=f"Strength session: {session_row.focus or 'mixed'}",
            description=session_row.notes,
            source=session_row.source,
            ref_table='strength_session',
            ref_id=str(session_row.id),
            tags=['strength', session_row.focus or 'mixed'],
        )
    )


def import_strength_sessions(session: Session, user_id: str, sessions: list[StrengthSessionInput]) -> tuple[int, int]:
    imported_sessions = 0
    imported_sets = 0
    min_date = date.max
    max_date = date.min

    for payload in sessions:
        session_row = _upsert_strength_session(session, user_id, payload)
        imported_sessions += 1
        imported_sets += len(payload.sets)

        min_date = min(min_date, payload.session_date)
        max_date = max(max_date, payload.session_date)

        _append_timeline_event(session, user_id, session_row)

    if imported_sessions > 0:
        recalculate_metrics(session, user_id=user_id, start_date=min_date, end_date=max_date)

    session.commit()
    return imported_sessions, imported_sets


def parse_strength_json(raw_text: str) -> list[StrengthSessionInput]:
    payload = json.loads(raw_text)
    if not isinstance(payload, list):
        raise ValueError('JSON payload must be a list of sessions.')
    return [StrengthSessionInput.model_validate(item) for item in payload]


def parse_strength_csv(raw_text: str) -> list[StrengthSessionInput]:
    reader = csv.DictReader(io.StringIO(raw_text))
    grouped: dict[str, dict] = {}

    for row in reader:
        source_session_id = row.get('source_session_id') or f"manual-{row['session_date']}"
        key = f"{row.get('source', 'csv')}::{source_session_id}"

        if key not in grouped:
            grouped[key] = {
                'source': row.get('source', 'csv'),
                'source_session_id': source_session_id,
                'session_date': row['session_date'],
                'started_at': row.get('started_at') or None,
                'duration_min': float(row['duration_min']) if row.get('duration_min') else None,
                'focus': row.get('focus') or None,
                'rpe': float(row['rpe']) if row.get('rpe') else None,
                'notes': row.get('notes') or None,
                'sets': [],
            }

        grouped[key]['sets'].append(
            {
                'exercise': row['exercise'],
                'set_index': int(row.get('set_index') or 1),
                'reps': int(row['reps']) if row.get('reps') else None,
                'load_kg': float(row['load_kg']) if row.get('load_kg') else None,
                'rir': float(row['rir']) if row.get('rir') else None,
                'is_assisted': str(row.get('is_assisted', 'false')).lower() in ('1', 'true', 'yes'),
                'assistance_kg': float(row['assistance_kg']) if row.get('assistance_kg') else None,
                'notes': row.get('set_notes') or None,
            }
        )

    return [StrengthSessionInput.model_validate(item) for item in grouped.values()]
