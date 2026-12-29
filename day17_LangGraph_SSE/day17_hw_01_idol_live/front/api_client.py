"""Streamlit에서 FastAPI로 보내는 요청을 한곳에 모읍니다."""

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


def image_url(path: str | None) -> str | None:
    if path and IMAGE_PATH.fullmatch(path):
        return API_URL + path
    return None
