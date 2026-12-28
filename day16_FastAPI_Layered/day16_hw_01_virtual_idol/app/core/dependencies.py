"""조회 요청마다 사용할 DB 연결을 제공합니다."""

from collections.abc import Iterator
from contextlib import closing
from sqlite3 import Connection
from typing import Annotated

from fastapi import Depends

from app.db.database import connect_db


def get_db() -> Iterator[Connection]:
    with closing(connect_db()) as connection:
        yield connection


DatabaseConnection = Annotated[Connection, Depends(get_db)]
