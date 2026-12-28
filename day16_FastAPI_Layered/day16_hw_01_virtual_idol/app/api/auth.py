"""팬 가입, 로그인, 내 회원 정보 API."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import AfterValidator, BaseModel, SecretStr, StringConstraints

from app.core.dependencies import CurrentUser, DatabaseConnection
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["회원과 로그인"])

NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def validate_password(password: SecretStr) -> SecretStr:
    if not password.get_secret_value().strip():
        raise ValueError("비밀번호를 입력해 주세요.")
    return password


class LoginRequest(BaseModel):
    username: NonBlankText
    password: Annotated[SecretStr, AfterValidator(validate_password)]


class SignupRequest(LoginRequest):
    nickname: NonBlankText


class Member(BaseModel):
    nickname: str
    role: Literal["fan", "manager"]


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


@router.post(
    "/signup",
    status_code=201,
    response_model=Member,
    responses={409: {"description": "이미 가입한 아이디"}},
)
def signup(body: SignupRequest, connection: DatabaseConnection) -> dict[str, str]:
    try:
        return auth_service.signup(
            connection, body.username, body.password.get_secret_value(), body.nickname
        )
    except auth_service.UsernameTaken as error:
        raise HTTPException(status_code=409, detail="이미 가입한 아이디입니다.") from error


@router.post(
    "/login",
    response_model=LoginResponse,
    responses={401: {"description": "아이디 또는 비밀번호 불일치"}},
)
def login(body: LoginRequest, connection: DatabaseConnection) -> dict[str, str]:
    try:
        token = auth_service.login(connection, body.username, body.password.get_secret_value())
    except auth_service.InvalidCredentials as error:
        raise HTTPException(
            status_code=401,
            detail="아이디 또는 비밀번호가 올바르지 않습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=Member, responses={401: {"description": "인증 필요"}})
def me(user: CurrentUser) -> dict[str, str]:
    return {"nickname": user["nickname"], "role": user["role"]}
