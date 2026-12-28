"""버추얼 아이돌 API의 진입점."""

import logging
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import idols, schedules
from app.core.config import PROFILE_URL_PREFIX, PROFILES_DIR
from app.db.database import initialize_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    yield


app = FastAPI(title="버추얼 아이돌 챗봇", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.mount(PROFILE_URL_PREFIX, StaticFiles(directory=PROFILES_DIR), name="profiles")


@app.exception_handler(sqlite3.Error)
async def handle_database_error(request: Request, error: sqlite3.Error) -> JSONResponse:
    logger.error("일정 또는 아이돌 조회 중 DB 오류가 발생했습니다.", exc_info=error)
    return JSONResponse(status_code=500, content={"detail": "데이터를 조회하지 못했습니다."})
