from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db.session import get_session
from app.schemas.domain import SyncRequest, SyncResponse
from app.services.sync_service import run_garmin_sync

router = APIRouter(prefix='/sync', tags=['sync'])


@router.post('/garmin', response_model=SyncResponse)
def sync_garmin(payload: SyncRequest, session: Session = Depends(get_session)) -> SyncResponse:
    return run_garmin_sync(
        session,
        user_id='default-user',
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
