"""SQLite에서 일정을 조회하고 등록합니다."""

from sqlite3 import Connection, Row


def list_schedules(
    connection: Connection,
    idol_number: int | None,
    starts_from: str | None,
    starts_before: str | None,
) -> list[Row]:
    conditions = []
    parameters = []
    if idol_number is not None:
        conditions.append("idol_number = ?")
        parameters.append(str(idol_number))
    if starts_from is not None:
        conditions.append("starts_at >= ?")
        parameters.append(starts_from)
    if starts_before is not None:
        conditions.append("starts_at < ?")
        parameters.append(starts_before)

    query = "SELECT schedule_number, idol_number, title, kind, starts_at FROM schedules"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY starts_at, schedule_number"
    return connection.execute(query, parameters).fetchall()


def create_schedule(
    connection: Connection, idol_number: int, title: str, kind: str, starts_at: str
) -> Row | None:
    return connection.execute(
        """
        INSERT INTO schedules (idol_number, title, kind, starts_at)
        SELECT idol_number, ?, ?, ? FROM idols WHERE idol_number = ?
        ON CONFLICT(idol_number, starts_at) DO NOTHING
        RETURNING schedule_number, idol_number, title, kind, starts_at
        """,
        (title, kind, starts_at, str(idol_number)),
    ).fetchone()


def upcoming_schedules(
    connection: Connection, idol_number: int, now: str, kind: str | None,
) -> list[Row]:
    return connection.execute(
        """
        SELECT title, kind, starts_at FROM schedules
        WHERE idol_number = ? AND starts_at > ? AND (? IS NULL OR kind = ?)
        ORDER BY starts_at, schedule_number LIMIT 3
        """,
        (idol_number, now, kind, kind),
    ).fetchall()
