"""Streamlit에서 FastAPI로 보내는 요청을 한곳에 모읍니다."""

from collections.abc import Iterator
import json
import os
import re

import httpx

API_URL = os.environ.get("IDOL_API_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = httpx.Timeout(15.0, connect=5.0)
CHAT_TIMEOUT = httpx.Timeout(15.0, connect=5.0, read=330.0)
IMAGE_PATH = re.compile(r"/(?:profiles|photos)/[A-Za-z0-9_-]+\.png")


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ApiTimeout(ApiError):
    """API에 연결하거나 응답을 기다리던 중 제한 시간이 지났습니다."""


def _response_json(response: httpx.Response):
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if not response.is_success:
        detail = payload.get("detail") if isinstance(payload, dict) else None
        if isinstance(detail, str):
            message = detail
        elif response.status_code == 422:
            message = "입력값을 확인해 주세요."
        else:
            message = "요청을 처리하지 못했어요. 잠시 뒤 다시 확인해 주세요."
        raise ApiError(message, response.status_code)
    if payload is None:
        raise ApiError("서버 응답을 읽지 못했어요.")
    return payload


def request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    data: dict | None = None,
    params: dict | None = None,
    timeout: httpx.Timeout = REQUEST_TIMEOUT,
):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = httpx.request(
            method, API_URL + path, headers=headers, json=data, params=params, timeout=timeout,
        )
    except httpx.TimeoutException as error:
        raise ApiTimeout("서버 응답을 기다리는 시간이 지났어요.") from error
    except httpx.RequestError as error:
        raise ApiError("API 서버에 연결하지 못했어요. 서버가 켜져 있는지 확인해 주세요.") from error

    if response.status_code == 204:
        return None
    return _response_json(response)


def _chat_events(lines: Iterator[str]) -> Iterator[tuple[str, dict]]:
    name = ""
    data_lines: list[str] = []
    for line in lines:
        if not line:
            event_name = name
            name = ""
            data_text = "\n".join(data_lines)
            data_lines.clear()
            if event_name not in ("tool_start", "text_delta", "done"):
                continue
            try:
                payload = json.loads(data_text)
            except ValueError as error:
                raise ApiError("실시간 대화의 응답을 읽지 못했어요.") from error
            if not isinstance(payload, dict):
                raise ApiError("실시간 대화의 응답 형식이 올바르지 않아요.")
            if event_name == "tool_start":
                valid = isinstance(payload.get("message"), str)
            elif event_name == "text_delta":
                valid = isinstance(payload.get("text"), str)
            else:
                valid = "photo_url" in payload and (
                    payload["photo_url"] is None or isinstance(payload["photo_url"], str)
                )
            if not valid:
                raise ApiError("실시간 대화의 응답 형식이 올바르지 않아요.")
            yield event_name, payload
            if event_name == "done":
                return
            continue

        field, _, value = line.partition(":")
        value = value.removeprefix(" ")
        if field == "event":
            name = value
        elif field == "data":
            data_lines.append(value)

    raise ApiError("응답이 중간에 끊겼어요. 대화 기록을 다시 확인해 주세요.")


def stream_chat(idol_number: int, token: str, message: str) -> Iterator[tuple[str, dict]]:
    path = f"/chat/{idol_number}/messages/stream"
    headers = {"Authorization": f"Bearer {token}", "Accept": "text/event-stream"}
    try:
        with httpx.stream(
            "POST", API_URL + path, headers=headers, json={"message": message}, timeout=CHAT_TIMEOUT,
        ) as response:
            if not response.is_success:
                response.read()
                _response_json(response)
            media_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if response.status_code != 200 or media_type != "text/event-stream":
                raise ApiError("실시간 대화 응답을 받지 못했어요.")
            yield from _chat_events(response.iter_lines())
    except httpx.TimeoutException as error:
        raise ApiTimeout("응답 시간이 지났어요. 대화 기록을 다시 확인해 주세요.") from error
    except httpx.RequestError as error:
        raise ApiError("실시간 대화 연결이 끊겼어요. 대화 기록을 다시 확인해 주세요.") from error


def image_url(path: str | None) -> str | None:
    if path and IMAGE_PATH.fullmatch(path):
        return API_URL + path
    return None
