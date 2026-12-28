"""조건에 맞는 일정 목록을 SQLite에서 조회합니다."""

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
