from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = ""
    jwt_secret: str = Field(default="", repr=False)
    session_hours: int = 8
    cookie_secure: bool = False  # set to true behind HTTPS
    login_attempts: int = 8  # per e-mail address and per client, in 15 minutes
    model_dir: Path = ROOT / ".local" / "models"
    cpu_threads: int = 4
    warm_models: bool = True
    max_audio_mb: int = 15
    frontend_dist: Path = ROOT / "frontend" / "dist"


@lru_cache
def get_settings() -> Settings:
    return Settings()
