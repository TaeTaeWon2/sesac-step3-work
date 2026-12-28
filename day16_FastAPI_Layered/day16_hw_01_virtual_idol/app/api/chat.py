"""로그인한 팬의 아이돌 대화와 기록 API입니다."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, StringConstraints

from app.core.dependencies import ChatAgent, CurrentUser, DatabaseConnection
from app.services import chat_service

router = APIRouter(prefix="/chat", tags=["대화"])
IdolNumber = Annotated[int, Path(gt=0)]
NOT_FOUND = {404: {"description": "없는 아이돌"}, 401: {"description": "인증 필요"}}


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatReply(BaseModel):
    reply: str
    photo_url: str | None


class ChatTurn(ChatReply):
    message: str


@router.post("/{idol_number}/messages", response_model=ChatReply, responses=NOT_FOUND)
def send_message(
    idol_number: IdolNumber, body: ChatRequest, connection: DatabaseConnection,
    user: CurrentUser, agent: ChatAgent,
) -> dict:
    try:
        return chat_service.converse(connection, agent, user["user_number"], idol_number, body.message)
    except chat_service.IdolNotFound as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.") from error
    except chat_service.ChatUnavailable as error:
        raise HTTPException(status_code=500, detail="지금은 답변을 준비하지 못했습니다.") from error


@router.get("/{idol_number}/messages", response_model=list[ChatTurn], responses=NOT_FOUND)
def list_messages(
    idol_number: IdolNumber, connection: DatabaseConnection, user: CurrentUser,
) -> list[dict]:
    try:
        return chat_service.list_turns(connection, user["user_number"], idol_number)
    except chat_service.IdolNotFound as error:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.") from error
