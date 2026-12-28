"""로그인한 회원의 메모만 반환하거나 삭제합니다."""

from sqlite3 import Connection

from app.db import memory_store


class MemoryNotFound(Exception):
    """해당 번호의 메모가 없습니다."""


class MemoryAccessDenied(Exception):
    """해당 번호의 메모가 다른 회원에게 속합니다."""


def list_memories(connection: Connection, user_number: int) -> list[dict]:
    return [dict(row) for row in memory_store.list_memories(connection, user_number)]


def delete_memory(connection: Connection, user_number: int, memory_number: int) -> None:
    with connection:
        if memory_store.delete_owned_memory(connection, user_number, memory_number):
            return
        if memory_store.memory_exists(connection, memory_number):
            raise MemoryAccessDenied
        raise MemoryNotFound
