"""공개 일정 조회 API."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AfterValidator, BaseModel, StringConstraints

from app.core.dependencies import DatabaseConnection
from app.services import schedule_service

router = APIRouter(prefix="/schedules", tags=["일정 조회"])


def validate_month(month: str) -> str:
    try:
        date.fromisoformat(f"{month}-01")
    except ValueError as error:
        raise ValueError("실제 달을 YYYY-MM 형식으로 입력해 주세요.") from error
    return month


Month = Annotated[
    str, StringConstraints(pattern=r"^[0-9]{4}-[0-9]{2}$"), AfterValidator(validate_month)
]


class Schedule(BaseModel):
    schedule_number: int
    idol_number: int
    title: str
    kind: str
    starts_at: str


@router.get("", summary="아이돌 일정 조회", response_model=list[Schedule])
def list_schedules(
    connection: DatabaseConnection,
    idol_number: Annotated[int | None, Query(gt=0)] = None,
    month: Annotated[Month | None, Query(description="한국 기준 YYYY-MM")] = None,
) -> list[dict]:
    return schedule_service.list_schedules(connection, idol_number, month)
