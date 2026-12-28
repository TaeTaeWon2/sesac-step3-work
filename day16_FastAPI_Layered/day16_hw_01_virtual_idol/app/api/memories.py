"""로그인한 회원의 메모 조회·삭제 API."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from pydantic import BaseModel

from app.core.dependencies import CurrentUser, DatabaseConnection
from app.services import memory_service

router = APIRouter(prefix="/memories", tags=["메모"])


class Memory(BaseModel):
    memory_number: int
    idol_number: int
    content: str


@router.get("", response_model=list[Memory], responses={401: {"description": "인증 필요"}})
def list_memories(connection: DatabaseConnection, user: CurrentUser) -> list[dict]:
    return memory_service.list_memories(connection, user["user_number"])


@router.delete(
    "/{memory_number}",
    status_code=204,
    response_class=Response,
    responses={
        401: {"description": "인증 필요"},
        403: {"description": "다른 회원의 메모"},
        404: {"description": "없는 메모"},
    },
)
def delete_memory(
    memory_number: Annotated[int, Path(gt=0)],
    connection: DatabaseConnection,
    user: CurrentUser,
) -> Response:
    try:
        memory_service.delete_memory(connection, user["user_number"], memory_number)
    except memory_service.MemoryAccessDenied as error:
        raise HTTPException(status_code=403, detail="다른 회원의 메모는 삭제할 수 없습니다.") from error
    except memory_service.MemoryNotFound as error:
        raise HTTPException(status_code=404, detail="메모를 찾을 수 없습니다.") from error
    return Response(status_code=204)
