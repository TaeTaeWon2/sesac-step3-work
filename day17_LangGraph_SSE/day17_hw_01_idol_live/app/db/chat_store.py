"""팬과 아이돌별로 대화 기록을 조회하고 저장합니다."""

from sqlite3 import Connection, Row


def list_turns(connection: Connection, user_number: int, idol_number: int) -> list[Row]:
    return connection.execute(
        """
        SELECT message, reply, photo_url
        FROM chat_turns WHERE user_number = ? AND idol_number = ?
        ORDER BY turn_number
        """,
        (user_number, idol_number),
    ).fetchall()


def recent_turns(connection: Connection, user_number: int, idol_number: int) -> list[Row]:
    rows = connection.execute(
        """
        SELECT message, reply
        FROM chat_turns WHERE user_number = ? AND idol_number = ?
        ORDER BY turn_number DESC LIMIT 5
        """,
        (user_number, idol_number),
    ).fetchall()
    return rows[::-1]


def add_turn(
    connection: Connection, user_number: int, idol_number: int,
    message: str, reply: str, photo_url: str | None,
) -> None:
    connection.execute(
        """
        INSERT INTO chat_turns (user_number, idol_number, message, reply, photo_url)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_number, idol_number, message, reply, photo_url),
    )
