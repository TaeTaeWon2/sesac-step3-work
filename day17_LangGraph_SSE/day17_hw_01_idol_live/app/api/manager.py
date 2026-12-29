"""매니저 전용 일정 등록 API."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.api.schedules import Schedule
from app.core.dependencies import DatabaseConnection, require_manager
from app.services import schedule_service

router = APIRouter(
    prefix="/manager",
    tags=["매니저 일정 등록"],
    dependencies=[Depends(require_manager)],
)

NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def validate_start_time(starts_at: str) -> str:
    try:
        parsed = datetime.fromisoformat(starts_at)
    except ValueError as error:
        raise ValueError("시작 시각을 YYYY-MM-DDTHH:MM 형식으로 입력해 주세요.") from error
    if parsed.tzinfo is not None or parsed.isoformat(timespec="minutes") != starts_at:
        raise ValueError("시작 시각을 YYYY-MM-DDTHH:MM 형식의 한국 시간으로 입력해 주세요.")
    return starts_at


class CreateSchedule(BaseModel):
    idol_number: Annotated[int, Field(gt=0)]
    title: NonBlankText
    kind: NonBlankText
    starts_at: Annotated[str, AfterValidator(validate_start_time)]


@router.post(
    "/schedules",
    status_code=201,
    response_model=Schedule,
    responses={
        401: {"description": "인증 필요"},
        403: {"description": "매니저 권한 필요"},
        404: {"description": "없는 아이돌"},
        409: {"description": "같은 아이돌과 시작 시각의 일정이 이미 있음"},
    },
)
def create_schedule(body: CreateSchedule, connection: DatabaseConnection) -> dict:
    try:
        return schedule_service.create_schedule(connection, **body.model_dump())
    except schedule_service.ScheduleIdolNotFound as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.") from error
    except schedule_service.ScheduleTimeConflict as error:
        raise HTTPException(
            status_code=409, detail="같은 시작 시각에 이 아이돌의 일정이 있습니다."
        ) from error
