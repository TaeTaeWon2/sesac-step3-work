"""한국 기준 월 필터를 일정 조회 범위로 바꿉니다."""

from datetime import date, timedelta
from sqlite3 import Connection

from app.db import schedule_store


def list_schedules(
    connection: Connection,
    idol_number: int | None,
    month: str | None,
) -> list[dict]:
    starts_from = starts_before = None
    if month is not None:
        first_day = date.fromisoformat(f"{month}-01")
        starts_from = f"{first_day.isoformat()}T00:00"
        if first_day != date(9999, 12, 1):
            next_month = (first_day.replace(day=28) + timedelta(days=4)).replace(day=1)
            starts_before = f"{next_month.isoformat()}T00:00"

    rows = schedule_store.list_schedules(connection, idol_number, starts_from, starts_before)
    return [dict(row) for row in rows]
