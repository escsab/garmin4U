from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.domain import ImportStrengthResponse, StrengthSessionInput
from app.services.strength_service import import_strength_sessions, parse_strength_csv, parse_strength_json

router = APIRouter(prefix='/strength', tags=['strength'])


@router.post('/manual', response_model=ImportStrengthResponse)
def import_manual(
    payload: list[StrengthSessionInput],
    session: Session = Depends(get_session),
) -> ImportStrengthResponse:
    sessions, sets = import_strength_sessions(session, user_id='default-user', sessions=payload)
    return ImportStrengthResponse(imported_sessions=sessions, imported_sets=sets)


@router.post('/import/json', response_model=ImportStrengthResponse)
async def import_json(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> ImportStrengthResponse:
    raw = await file.read()
    try:
        sessions = parse_strength_json(raw.decode('utf-8'))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f'Invalid JSON format: {exc}') from exc

    imported_sessions, imported_sets = import_strength_sessions(session, user_id='default-user', sessions=sessions)
    return ImportStrengthResponse(imported_sessions=imported_sessions, imported_sets=imported_sets)


@router.post('/import/csv', response_model=ImportStrengthResponse)
async def import_csv(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> ImportStrengthResponse:
    raw = await file.read()
    try:
        sessions = parse_strength_csv(raw.decode('utf-8'))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f'Invalid CSV format: {exc}') from exc

    imported_sessions, imported_sets = import_strength_sessions(session, user_id='default-user', sessions=sessions)
    return ImportStrengthResponse(imported_sessions=imported_sessions, imported_sets=imported_sets)
