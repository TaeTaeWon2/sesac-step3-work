"""SQLite 연결, 테이블 생성, JSON 초기 적재를 담당합니다."""

import json
import logging
import sqlite3
from contextlib import closing
from datetime import datetime

from app.core.config import DATA_DIR, DB_PATH

logger = logging.getLogger(__name__)

CREATE_IDOLS = """
    CREATE TABLE IF NOT EXISTS idols (
        idol_number INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        image TEXT NOT NULL,
        age INTEGER NOT NULL,
        personality TEXT NOT NULL,
        speaking_style TEXT NOT NULL,
        world TEXT NOT NULL,
        look TEXT NOT NULL,
        likes TEXT NOT NULL,
        catchphrase TEXT NOT NULL
    )
"""
CREATE_SCHEDULES = """
    CREATE TABLE IF NOT EXISTS schedules (
        schedule_number INTEGER PRIMARY KEY,
        idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
        title TEXT NOT NULL,
        kind TEXT NOT NULL,
        starts_at TEXT NOT NULL
    )
"""

CREATE_USERS = """
    CREATE TABLE IF NOT EXISTS users (
        user_number INTEGER PRIMARY KEY,
        username TEXT NOT NULL UNIQUE,
        nickname TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('fan', 'manager')),
        password_salt BLOB NOT NULL,
        password_hash BLOB NOT NULL
    )
"""
CREATE_SESSIONS = """
    CREATE TABLE IF NOT EXISTS sessions (
        token_hash BLOB NOT NULL PRIMARY KEY,
        user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
        expires_at INTEGER NOT NULL
    )
"""
CREATE_MEMORIES = """
    CREATE TABLE IF NOT EXISTS memories (
        memory_number INTEGER PRIMARY KEY,
        user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
        idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
        content TEXT NOT NULL
    )
"""

CREATE_CHAT_TURNS = """
    CREATE TABLE IF NOT EXISTS chat_turns (
        turn_number INTEGER PRIMARY KEY,
        user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
        idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
        message TEXT NOT NULL,
        reply TEXT NOT NULL,
        photo_url TEXT
    )
"""
CREATE_PHOTO_RESERVATIONS = """
    CREATE TABLE IF NOT EXISTS photo_reservations (
        photo_id TEXT NOT NULL PRIMARY KEY,
        user_number INTEGER NOT NULL REFERENCES users(user_number) ON DELETE CASCADE,
        kst_day TEXT NOT NULL,
        expires_at INTEGER
    )
"""


def connect_db() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
    except sqlite3.Error:
        connection.close()
        raise
    return connection


def initialize_db() -> None:
    try:
        idols = json.loads((DATA_DIR / "idols.json").read_text(encoding="utf-8-sig"))
        schedules = json.loads((DATA_DIR / "schedules.json").read_text(encoding="utf-8-sig"))
        for schedule in schedules:
            starts_at = schedule["starts_at"]
            parsed = datetime.fromisoformat(starts_at)
            if parsed.tzinfo is not None or parsed.isoformat(timespec="minutes") != starts_at:
                raise ValueError(f"Invalid schedule start time: {starts_at!r}")

        with closing(connect_db()) as connection, connection:
            connection.execute("BEGIN")
            connection.execute(CREATE_IDOLS)
            connection.execute(CREATE_SCHEDULES)
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS schedules_idol_start "
                "ON schedules (idol_number, starts_at)"
            )
            connection.execute(CREATE_USERS)
            connection.execute(CREATE_SESSIONS)
            connection.execute(CREATE_MEMORIES)
            connection.execute(CREATE_CHAT_TURNS)
            connection.execute(CREATE_PHOTO_RESERVATIONS)
            connection.execute(
                "CREATE INDEX IF NOT EXISTS chat_turns_owner "
                "ON chat_turns (user_number, idol_number, turn_number)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS photo_reservations_owner_day "
                "ON photo_reservations (user_number, kst_day)"
            )
            connection.executemany(
                """
                INSERT INTO idols (
                    idol_number, name, image, age, personality, speaking_style,
                    world, look, likes, catchphrase
                ) VALUES (
                    :idol_number, :name, :image, :age, :personality, :speaking_style,
                    :world, :look, :likes, :catchphrase
                )
                ON CONFLICT(idol_number) DO NOTHING
                """,
                [{**idol, "likes": json.dumps(idol["likes"], ensure_ascii=False)} for idol in idols],
            )
            connection.executemany(
                """
                INSERT INTO schedules (schedule_number, idol_number, title, kind, starts_at)
                VALUES (:schedule_number, :idol_number, :title, :kind, :starts_at)
                ON CONFLICT(schedule_number) DO NOTHING
                """,
                schedules,
            )
    except (OSError, TypeError, ValueError, KeyError, sqlite3.Error):
        logger.exception("아이돌과 일정 초기 데이터를 준비하지 못했습니다.")
        raise
    logger.info("아이돌과 일정 초기 데이터 준비를 마쳤습니다.")
