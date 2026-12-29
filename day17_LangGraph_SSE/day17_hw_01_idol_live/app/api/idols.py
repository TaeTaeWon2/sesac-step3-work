"""공개 아이돌 조회 API."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel

from app.core.dependencies import DatabaseConnection
from app.services import idol_service

router = APIRouter(prefix="/idols", tags=["아이돌"])


class IdolSummary(BaseModel):
    idol_number: int
    name: str
    image_url: str


class IdolProfile(IdolSummary):
    age: int
    personality: str
    speaking_style: str
    world: str
    look: str
    likes: list[str]
    catchphrase: str


@router.get("", summary="아이돌 목록 보기", response_model=list[IdolSummary])
def list_idols(connection: DatabaseConnection) -> list[dict]:
    return idol_service.list_idols(connection)


@router.get(
    "/{idol_number}",
    summary="아이돌 프로필 보기",
    response_model=IdolProfile,
    responses={404: {"description": "없는 아이돌"}},
)
def get_idol(
    idol_number: Annotated[int, Path(gt=0)],
    connection: DatabaseConnection,
) -> dict:
    profile = idol_service.find_idol(connection, idol_number)
    if profile is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return profile
