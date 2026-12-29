"""아이돌 목록과 상세 프로필을 SQLite에서 조회합니다."""

from sqlite3 import Connection, Row


def list_idols(connection: Connection) -> list[Row]:
    return connection.execute(
        "SELECT idol_number, name, image FROM idols ORDER BY idol_number"
    ).fetchall()


def find_idol(connection: Connection, idol_number: int) -> Row | None:
    return connection.execute(
        """
        SELECT idol_number, name, image, age, personality, speaking_style,
               world, look, likes, catchphrase
        FROM idols
        WHERE idol_number = ?
        """,
        (str(idol_number),),
    ).fetchone()
