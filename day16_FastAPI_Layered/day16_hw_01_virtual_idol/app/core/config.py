"""과제 폴더를 기준으로 경로를 정합니다."""

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = PROJECT_DIR / "idol.db"
PROFILES_DIR = DATA_DIR / "profiles"
PROFILE_URL_PREFIX = "/profiles"
SESSION_TTL_SECONDS = 60 * 60
