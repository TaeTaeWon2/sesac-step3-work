"""저장된 아이돌 데이터를 공개 응답에 맞게 정리합니다."""

import json
from sqlite3 import Connection

from app.core.config import PROFILE_URL_PREFIX
from app.db import idol_store


def list_idols(connection: Connection) -> list[dict]:
    return [
        {
            "idol_number": row["idol_number"],
            "name": row["name"],
            "image_url": f"{PROFILE_URL_PREFIX}/{row['image']}",
        }
        for row in idol_store.list_idols(connection)
    ]


def find_idol(connection: Connection, idol_number: int) -> dict | None:
    row = idol_store.find_idol(connection, idol_number)
    if row is None:
        return None
    profile = dict(row)
    filename = profile.pop("image")
    profile["image_url"] = f"{PROFILE_URL_PREFIX}/{filename}"
    profile["likes"] = json.loads(profile["likes"])
    return profile
