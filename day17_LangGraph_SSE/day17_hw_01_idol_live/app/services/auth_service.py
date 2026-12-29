"""비밀번호 검증과 만료형 로그인 토큰을 처리합니다."""

import hashlib
import hmac
import secrets
import time
from sqlite3 import Connection, Row

from app.core.config import SESSION_TTL_SECONDS
from app.db import user_store


class UsernameTaken(Exception):
    """이미 가입한 아이디입니다."""


class InvalidCredentials(Exception):
    """아이디 또는 비밀번호가 일치하지 않습니다."""


def _password_hash(password: str, salt: bytes) -> bytes:
    # OWASP의 scrypt 설정 중 약 32 MiB 메모리를 사용하는 조합입니다.
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2
    )


def _create_user(
    connection: Connection, username: str, nickname: str, password: str, role: str
) -> Row | None:
    salt = secrets.token_bytes(16)
    password_hash = _password_hash(password, salt)
    with connection:
        return user_store.create_user(connection, username, nickname, role, salt, password_hash)


def ensure_manager(connection: Connection) -> None:
    """README가 정한 로컬 실습용 매니저를 처음 시작할 때 만듭니다."""
    if user_store.find_credentials(connection, "manager") is None:
        _create_user(connection, "manager", "매니저", "manager1234", "manager")


def signup(
    connection: Connection, username: str, password: str, nickname: str
) -> dict[str, str]:
    user = _create_user(connection, username, nickname, password, "fan")
    if user is None:
        raise UsernameTaken
    return {"nickname": user["nickname"], "role": user["role"]}


def login(connection: Connection, username: str, password: str) -> str:
    credentials = user_store.find_credentials(connection, username)
    if credentials is None or not hmac.compare_digest(
        _password_hash(password, credentials["password_salt"]), credentials["password_hash"]
    ):
        raise InvalidCredentials

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).digest()
    with connection:
        user_store.create_session(
            connection, token_hash, credentials["user_number"], int(time.time()) + SESSION_TTL_SECONDS
        )
    return token


def find_current_user(connection: Connection, token: str) -> Row | None:
    token_hash = hashlib.sha256(token.encode("utf-8")).digest()
    return user_store.find_session_user(connection, token_hash, int(time.time()))
