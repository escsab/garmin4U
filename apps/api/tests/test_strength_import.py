from __future__ import annotations

from app.services.strength_service import parse_strength_csv, parse_strength_json


def test_parse_strength_json_sessions() -> None:
    payload = '[{"source":"manual","source_session_id":"a1","session_date":"2026-05-10","sets":[{"exercise":"bench press","reps":5,"load_kg":80}]}]'
    sessions = parse_strength_json(payload)
    assert len(sessions) == 1
    assert sessions[0].sets[0].exercise == 'bench press'


def test_parse_strength_csv_grouping() -> None:
    csv_data = """source,source_session_id,session_date,exercise,set_index,reps,load_kg
csv,s1,2026-05-10,bench press,1,5,80
csv,s1,2026-05-10,bench press,2,5,82.5
"""
    sessions = parse_strength_csv(csv_data)
    assert len(sessions) == 1
    assert len(sessions[0].sets) == 2
