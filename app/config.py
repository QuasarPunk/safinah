from pathlib import Path

from pydantic import PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",
        env_prefix="SAFINAH_",
        extra="ignore",
    )
    database: Path = Path("data/safinah.db")
    uploads: Path = Path("data/uploads")
    max_bytes: PositiveInt = 10 * 1024 * 1024
    max_pixels: PositiveInt = 20000000
    max_side: PositiveInt = 8192
