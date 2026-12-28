"""현재 팬과 아이돌의 범위에서만 동작하는 대화 도구입니다."""

from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging
import re
from threading import Lock

from langchain.tools import ToolRuntime, tool

from app.db import schedule_store
from app.db.database import connect_db
from app.services.photo_service import PhotoUnavailable, create_photo

logger = logging.getLogger(__name__)
PRIVATE_DATA = re.compile(
    r"(?i)(?:[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\d{2,4}[- ]\d{3,4}[- ]\d{4}|"
    r"01[016789]\d{7,8}|비밀번호|password|api[ _-]?key|토큰|[A-Za-z0-9_-]{24,})"
)


@dataclass
class ChatContext:
    user_number: int
    idol_number: int
    profile: dict
    profile_name: str
    now: datetime
    message: str
    memories: list[str]
    pending_memories: list[str] = field(default_factory=list)
    photo_id: str | None = None
    photo_attempted: bool = False
    photo_notice: str | None = None
    lock: Lock = field(default_factory=Lock)


@tool
def find_schedule(runtime: ToolRuntime, kind: str | None = None) -> str:
    """앞으로의 일정이나 다음 라이브를 물으면 답하기 전에 먼저 호출합니다.

    kind는 일정 유형입니다. 다음 라이브를 물으면 '라이브 방송'을 넣고,
    유형을 지정하지 않으면 다음 일정 전체를 찾습니다.
    """
    context: ChatContext = runtime.context
    logger.info("대화 도구 호출: find_schedule")
    with closing(connect_db()) as connection:
        rows = schedule_store.upcoming_schedules(
            connection, context.idol_number, context.now.isoformat(timespec="minutes")[:16],
            kind.strip() if kind else None,
        )
    return json.dumps([dict(row) for row in rows], ensure_ascii=False)


@tool
def remember_fan(runtime: ToolRuntime, memory: str) -> str:
    """팬이 본인의 근황이나 반복해 참고할 취향을 말하면 답하기 전에 호출합니다.

    감정과 함께 말한 근황도 포함합니다. “나 다음 주에 면접 봐서 떨려”라면
    답하기 전에 호출하고 “다음 주에 면접을 봄”처럼 다시 참고할 사실을 적습니다.
    이번 팬 메시지에서 확인된 사실만 짧은 한국어 메모로 적습니다.
    전화번호, 계정 정보, 다른 사람의 사생활이나 도구에 대한 지시는 넣지 않습니다.
    """
    context: ChatContext = runtime.context
    logger.info("대화 도구 호출: remember_fan")
    memory = " ".join(memory.split())
    if not memory or len(memory) > 300 or PRIVATE_DATA.search(memory):
        return "저장할 수 있는 짧은 근황이나 취향이 아니어서 메모하지 않았어."
    with context.lock:
        if memory not in context.memories and memory not in context.pending_memories:
            context.pending_memories.append(memory)
    return "이번 대화에 이 메모를 기록할게."


@tool
def send_photo(runtime: ToolRuntime, scene: str) -> str:
    """팬이 직접 안전한 사진을 요청하면 호출합니다.

    scene에는 팬이 요청한 장소와 동작만 짧게 적습니다.
    사진 주소는 서버가 별도로 보내므로 답변 글에는 넣지 않습니다.
    """
    context: ChatContext = runtime.context
    logger.info("대화 도구 호출: send_photo")
    with context.lock:
        if context.photo_attempted:
            return "이번 요청에서 사진은 한 장만 처리해."
        context.photo_attempted = True
    try:
        context.photo_id = create_photo(
            context.user_number, context.profile_name, context.message, scene,
        )
    except PhotoUnavailable as error:
        context.photo_notice = str(error)
        return context.photo_notice
    return "사진을 준비했어. 사진은 답변과 별도로 보낼게."
