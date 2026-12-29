"""기존 동기 대화 작업에서 화면에 보낼 이벤트를 골라 전달합니다."""

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import closing
import logging
import re
from threading import Event

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessageChunk

from app.db.database import connect_db
from app.services import chat_service
from app.services.photo_service import requested_photo

logger = logging.getLogger(__name__)
TOOL_NOTICES = {
    "find_schedule": "일정을 찾고 있어요.",
    "remember_fan": "이야기를 기억하고 있어요.",
    "send_photo": "사진을 그리고 있어요.",
}
TRAILING_WORD = re.compile(r"\s+\S*$")

type ChatEvent = tuple[str, dict[str, str | None]]


class StreamClosed(Exception):
    """브라우저가 이벤트 수신을 끝냈습니다."""


class ToolStartNotice(BaseCallbackHandler):
    def __init__(self, publish: Callable[[ChatEvent], None]):
        self.publish = publish

    def on_tool_start(self, serialized, input_str, **kwargs) -> None:
        name = (serialized or {}).get("name")
        if name in TOOL_NOTICES:
            self.publish(("tool_start", {"tool": name, "message": TOOL_NOTICES[name]}))


async def stream_turn(
    agent, user_number: int, idol_number: int, message: str, profile: dict,
) -> AsyncIterator[ChatEvent]:
    loop = asyncio.get_running_loop()
    events: asyncio.Queue[ChatEvent | None] = asyncio.Queue(maxsize=32)
    closed = Event()

    def publish(event: ChatEvent | None) -> None:
        if closed.is_set():
            raise StreamClosed
        submission = asyncio.run_coroutine_threadsafe(events.put(event), loop)
        while not closed.is_set():
            try:
                submission.result(timeout=0.2)
                return
            except TimeoutError:
                continue
        submission.cancel()
        raise StreamClosed

    sent = ""

    def send_text(text: str) -> None:
        nonlocal sent
        if text:
            publish(("text_delta", {"text": text}))
            sent += text

    def run_agent(agent, messages, context) -> str:
        result = {"messages": []}
        pending = ""
        message_id = None
        tool_call = False
        photo_requested = requested_photo(context.message)
        try:
            with closing(agent.stream(
                {"messages": messages}, config={"callbacks": [ToolStartNotice(publish)]},
                context=context, stream_mode=["messages", "values"], version="v2",
            )) as stream:
                for part in stream:
                    if closed.is_set():
                        raise StreamClosed
                    if part["type"] == "values":
                        result = part["data"]
                        continue
                    chunk, metadata = part["data"]
                    if not isinstance(chunk, AIMessageChunk) or metadata.get("langgraph_node") != "model":
                        continue
                    if chunk.id != message_id:
                        message_id = chunk.id
                        pending = ""
                        tool_call = False
                    if chunk.tool_call_chunks or chunk.tool_calls or chunk.invalid_tool_calls:
                        tool_call = True
                    if tool_call or (photo_requested and (not context.photo_attempted or context.photo_notice)):
                        continue
                    pending += chunk.text
                    # Keep the last word until its end is known, including links split across chunks.
                    tail = TRAILING_WORD.search(pending)
                    if tail is not None and tail.start() > 0:
                        text = chat_service.PHOTO_LINK.sub("", pending[:tail.start()])
                        ready = text.rstrip()
                        send_text(ready if sent else ready.lstrip())
                        pending = text[len(ready):] + pending[tail.start():]
        except StreamClosed:
            raise
        except Exception as error:
            return chat_service.reply_after_agent_error(context, error)
        if closed.is_set():
            raise StreamClosed
        return chat_service.reply_from_agent_result(result, context)

    def produce() -> None:
        try:
            with closing(connect_db()) as connection:
                result = chat_service.converse(
                    connection, agent, user_number, idol_number, message,
                    profile=profile, reply_with=run_agent,
                )
            reply = result["reply"]
            if not isinstance(reply, str) or not reply.startswith(sent):
                logger.warning("실시간 대화의 글 조각과 저장된 최종 답변이 일치하지 않습니다.")
                return
            send_text(reply[len(sent):])
            publish(("done", {"photo_url": result["photo_url"]}))
        except StreamClosed:
            return
        except Exception as error:
            logger.warning("실시간 대화가 완료되지 않았습니다: %s", type(error).__name__)
        finally:
            if not closed.is_set():
                try:
                    publish(None)
                except StreamClosed:
                    pass

    worker = asyncio.create_task(asyncio.to_thread(produce))
    try:
        while (event := await events.get()) is not None:
            yield event
        await worker
    finally:
        closed.set()
        if not worker.done():
            worker.cancel()
