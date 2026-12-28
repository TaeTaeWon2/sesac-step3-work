"""회원과 로그인 세션을 SQLite에서 관리합니다."""

from sqlite3 import Connection, Row

def find_credentials(connection: Connection, username: str) -> Row | None:
    return connection.execute(
        """
        SELECT user_number, password_salt, password_hash
        FROM users WHERE username = ?
        """,
        (username,),
    ).fetchone()


def create_user(
    connection: Connection,
    username: str,
    nickname: str,
    role: str,
    salt: bytes,
    password_hash: bytes,
) -> Row | None:
    return connection.execute(
        """
        INSERT INTO users (username, nickname, role, password_salt, password_hash)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(username) DO NOTHING
        RETURNING user_number, nickname, role
        """,
        (username, nickname, role, salt, password_hash),
    ).fetchone()


def create_session(
    connection: Connection, token_hash: bytes, user_number: int, expires_at: int
) -> None:
    connection.execute(
        "INSERT INTO sessions (token_hash, user_number, expires_at) VALUES (?, ?, ?)",
        (token_hash, user_number, expires_at),
    )


def find_session_user(connection: Connection, token_hash: bytes, now: int) -> Row | None:
    return connection.execute(
        """
        SELECT users.user_number, users.nickname, users.role
        FROM sessions JOIN users USING (user_number)
        WHERE sessions.token_hash = ? AND sessions.expires_at > ?
        """,
        (token_hash, now),
    ).fetchone()
