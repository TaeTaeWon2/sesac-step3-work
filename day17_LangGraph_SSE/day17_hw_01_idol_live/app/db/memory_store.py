"""메모 조회와 삭제에 로그인 회원 번호를 사용합니다."""

from sqlite3 import Connection, Row


def list_memories(connection: Connection, user_number: int) -> list[Row]:
    return connection.execute(
        """
        SELECT memory_number, idol_number, content
        FROM memories WHERE user_number = ? ORDER BY memory_number
        """,
        (user_number,),
    ).fetchall()


def delete_owned_memory(
    connection: Connection, user_number: int, memory_number: int
) -> bool:
    result = connection.execute(
        "DELETE FROM memories WHERE user_number = ? AND memory_number = ?",
        (user_number, str(memory_number)),
    )
    return result.rowcount == 1


def memory_exists(connection: Connection, memory_number: int) -> bool:
    return connection.execute(
        "SELECT 1 FROM memories WHERE memory_number = ?",
        (str(memory_number),),
    ).fetchone() is not None


def chat_memories(connection: Connection, user_number: int, idol_number: int) -> list[str]:
    return [
        row["content"] for row in connection.execute(
            """
            SELECT content FROM memories WHERE user_number = ? AND idol_number = ?
            ORDER BY memory_number
            """,
            (user_number, idol_number),
        )
    ]


def remember(connection: Connection, user_number: int, idol_number: int, content: str) -> None:
    connection.execute(
        """
        INSERT INTO memories (user_number, idol_number, content)
        SELECT ?, ?, ?
        WHERE NOT EXISTS (
            SELECT 1 FROM memories WHERE user_number = ? AND idol_number = ? AND content = ?
        )
        """,
        (user_number, idol_number, content, user_number, idol_number, content),
    )
