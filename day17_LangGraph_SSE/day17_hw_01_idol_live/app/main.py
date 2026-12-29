"""버추얼 아이돌 API의 진입점."""

import logging
import sqlite3
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agents.chat_agent import build_chat_agent
from app.api import auth, chat, idols, manager, memories, schedules
from app.core.config import PHOTO_URL_PREFIX, PHOTOS_DIR, PROFILE_URL_PREFIX, PROFILES_DIR, Settings
from app.db.database import connect_db, initialize_db
from app.services import auth_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    with closing(connect_db()) as connection:
        auth_service.ensure_manager(connection)
    PHOTOS_DIR.mkdir(exist_ok=True)
    app.state.chat_agent = build_chat_agent(Settings())
    yield


app = FastAPI(title="버추얼 아이돌 챗봇", lifespan=lifespan)
app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memories.router)
app.include_router(manager.router)
app.include_router(chat.router)
app.mount(PROFILE_URL_PREFIX, StaticFiles(directory=PROFILES_DIR), name="profiles")
app.mount(PHOTO_URL_PREFIX, StaticFiles(directory=PHOTOS_DIR, check_dir=False), name="photos")


@app.exception_handler(sqlite3.Error)
async def handle_database_error(request: Request, error: sqlite3.Error) -> JSONResponse:
    logger.error("API 요청 처리 중 DB 오류가 발생했습니다.", exc_info=error)
    return JSONResponse(status_code=500, content={"detail": "데이터를 처리하지 못했습니다."})


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    if request.url.path.rstrip("/") not in {"/auth/signup", "/auth/login"}:
        return await request_validation_exception_handler(request, error)

    # 가입·로그인의 입력 오류 응답에 입력된 비밀번호가 섞이지 않도록 합니다.
    details = [
        {"type": item["type"], "loc": item["loc"], "msg": item["msg"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})
