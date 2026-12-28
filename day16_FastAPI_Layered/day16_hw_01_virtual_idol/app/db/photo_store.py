"""완료된 사진과 진행 중인 예약을 함께 계산합니다."""

from sqlite3 import Connection


def reserve(
    connection: Connection, photo_id: str, user_number: int, day: str, now: int,
    expires_at: int, limit: int,
) -> bool:
    # 한 INSERT 문에서 슬롯 확인과 예약을 처리해 동시에 들어온 요청도 제한합니다.
    cursor = connection.execute(
        """
        INSERT INTO photo_reservations (photo_id, user_number, kst_day, expires_at)
        SELECT ?, ?, ?, ?
        WHERE (
            SELECT COUNT(*) FROM photo_reservations
            WHERE user_number = ? AND kst_day = ?
            AND (expires_at IS NULL OR expires_at > ?)
        ) < ?
        """,
        (photo_id, user_number, day, expires_at, user_number, day, now, limit),
    )
    return cursor.rowcount == 1


def complete(connection: Connection, photo_id: str, user_number: int, now: int) -> bool:
    cursor = connection.execute(
        """
        UPDATE photo_reservations SET expires_at = NULL
        WHERE photo_id = ? AND user_number = ? AND expires_at > ?
        """,
        (photo_id, user_number, now),
    )
    return cursor.rowcount == 1


def release(connection: Connection, photo_id: str, user_number: int) -> None:
    connection.execute(
        """
        DELETE FROM photo_reservations
        WHERE photo_id = ? AND user_number = ? AND expires_at IS NOT NULL
        """,
        (photo_id, user_number),
    )
