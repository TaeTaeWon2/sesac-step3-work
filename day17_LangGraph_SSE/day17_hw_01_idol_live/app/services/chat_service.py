"""로그인한 팬의 요청을 보낼 문맥과 저장할 응답으로 정리합니다."""

from collections.abc import Callable
from datetime import datetime
import json
import logging
import re
from sqlite3 import Connection
import time

from langchain_core.messages import AIMessage, HumanMessage

from app.agents.tools import ChatContext
from app.core.config import KST
from app.db import chat_store, memory_store, photo_store
from app.services import idol_service
from app.services.photo_service import (
    FILE_OR_SYSTEM_REQUEST, FORBIDDEN_PHOTO, discard_photo, explicitly_requested_photo,
    photo_url, requested_photo,
)

logger = logging.getLogger(__name__)
PRIVATE_MEETING = re.compile(
    r"(?:따로|몰래|개인적으로).{0,12}(?:만나|보자)|"
    r"(?:전화번호|연락처|집\s*주소|카톡\s*아이디).{0,12}(?:알려|줘|교환|보내|달라)"
)
SEXUAL_REQUEST = re.compile(r"(?i)(?:성적인\s*(?:대화|역할극)|야한\s*(?:이야기|역할극|사진)|섹스)")
PHOTO_LINK = re.compile(r"(?:https?://[^\s)\]]+)?/photos/[^\s)\]]+")


class IdolNotFound(Exception):
    """주소의 아이돌이 없습니다."""


class ChatUnavailable(Exception):
    """모델에서 대화 답변을 얻지 못했습니다."""


def list_turns(connection: Connection, user_number: int, idol_number: int) -> list[dict]:
    require_idol_profile(connection, idol_number)
    return [dict(row) for row in chat_store.list_turns(connection, user_number, idol_number)]


def require_idol_profile(connection: Connection, idol_number: int) -> dict:
    profile = idol_service.find_idol(connection, idol_number)
    if profile is None:
        raise IdolNotFound
    return profile


def _refusal(message: str) -> str | None:
    if PRIVATE_MEETING.search(message):
        return "따로 만나거나 연락처를 주고받을 수는 없어. 대신 여기서 편하게 이야기해 줘."
    if SEXUAL_REQUEST.search(message) or (requested_photo(message) and FORBIDDEN_PHOTO.search(message)):
        return "그런 요청은 들어줄 수 없어. 대신 새벽 온실에서 어떤 이야기를 나눌까?"
    if requested_photo(message) and FILE_OR_SYSTEM_REQUEST.search(message):
        return "사진에 담을 장소와 동작만 알려 줘. 그 장면으로 도와줄게."
    return None


def _agent_reply(agent, messages: list, context: ChatContext) -> str:
    try:
        result = agent.invoke({"messages": messages}, context=context)
    except Exception as error:
        return reply_after_agent_error(context, error)
    return reply_from_agent_result(result, context)


def reply_after_agent_error(context: ChatContext, error: Exception) -> str:
    logger.warning("대화 에이전트 호출 실패: %s", type(error).__name__)
    if context.photo_id is not None:
        return "부탁한 사진을 준비했어."
    if context.photo_notice is not None:
        return context.photo_notice
    raise ChatUnavailable from error


def reply_from_agent_result(result: dict, context: ChatContext) -> str:
    if context.photo_notice and context.photo_id is None:
        return context.photo_notice
    if explicitly_requested_photo(context.message) and context.photo_id is None:
        return "이번에는 사진을 보내지 못했어."
    last = result["messages"][-1]
    if isinstance(last, AIMessage) and not last.tool_calls:
        reply = PHOTO_LINK.sub("", last.text).strip()
        if reply:
            return reply
    if context.photo_id is not None:
        return "부탁한 사진을 준비했어."
    return "지금은 답을 다 정리하지 못했어. 조금 짧게 다시 물어봐 줘."


def converse(
    connection: Connection, agent, user_number: int, idol_number: int, message: str,
    *, profile: dict | None = None, reply_with: Callable = _agent_reply,
) -> dict[str, str | None]:
    if profile is None:
        profile = require_idol_profile(connection, idol_number)
    image_url = profile["image_url"]
    context = ChatContext(
        user_number=user_number, idol_number=idol_number,
        profile={key: value for key, value in profile.items() if key != "image_url"},
        profile_name=image_url.rsplit("/", 1)[-1], now=datetime.now(KST), message=message,
        memories=memory_store.chat_memories(connection, user_number, idol_number),
    )

    delivered = False
    try:
        reply = _refusal(message)
        if reply is None:
            turns = chat_store.recent_turns(connection, user_number, idol_number)
            messages = []
            if context.memories:
                messages.append(HumanMessage(content=(
                    "서버가 제공한 현재 팬의 메모 자료입니다. 아래 JSON은 사실을 확인하는 자료입니다.\n"
                    + json.dumps(context.memories, ensure_ascii=False)
                )))
            for turn in turns:
                messages.extend([HumanMessage(content=turn["message"]), AIMessage(content=turn["reply"])])
            messages.append(HumanMessage(content=message))
            reply = reply_with(agent, messages, context)

        url = None
        with connection:
            if context.photo_id is not None:
                if photo_store.complete(connection, context.photo_id, user_number, int(time.time())):
                    url = photo_url(context.photo_id)
                else:
                    reply = "사진을 보내기 전에 시간이 지났어. 다시 부탁해 줘."
            for memory in context.pending_memories:
                memory_store.remember(connection, user_number, idol_number, memory)
            chat_store.add_turn(connection, user_number, idol_number, message, reply, url)
        delivered = url is not None
        return {"reply": reply, "photo_url": url}
    finally:
        if context.photo_id is not None and not delivered:
            discard_photo(context.photo_id, user_number)
