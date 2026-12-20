from pathlib import Path

from pydantic import PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8-sig",
        env_prefix="SAFINAH_",
        extra="ignore",
    )
    database: Path = Path("data/safinah.db")
    uploads: Path = Path("data/uploads")
    max_bytes: PositiveInt = 10 * 1024 * 1024
    max_pixels: PositiveInt = 20000000
    max_side: PositiveInt = 8192

    def model_post_init(self, context):
        self.database = (ROOT / self.database).resolve()
        self.uploads = (ROOT / self.uploads).resolve()
        static = (ROOT / "app/static").resolve()
        if (
            self.database == self.uploads
            or self.database in self.uploads.parents
            or self.uploads in self.database.parents
            or any(
                path.is_relative_to(static) for path in (self.database, self.uploads)
            )
        ):
            raise ValueError("Rutas incompatibles")
