from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.chat import router as chat_router
from app.api.routers.analysis import router as analysis_router
from app.api.routers.dashboards import router as dashboards_router
from app.api.routers.recommendations import router as recommendations_router
from app.api.routers.strength import router as strength_router
from app.api.routers.sync import router as sync_router
from app.api.routers.system import router as system_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import init_db
from app.services.scheduler_service import start_scheduler, stop_scheduler

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://127.0.0.1:3000'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(system_router)
app.include_router(sync_router, prefix='/api')
app.include_router(dashboards_router, prefix='/api')
app.include_router(strength_router, prefix='/api')
app.include_router(chat_router, prefix='/api')
app.include_router(recommendations_router, prefix='/api')
app.include_router(analysis_router, prefix='/api')
