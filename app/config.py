from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_prefix="SAFINAH_",
        extra="ignore",
        hide_input_in_errors=True,
    )
    mode: Literal["development", "production", "test", "demo"]
    database_url: str = Field(repr=False)
    migration_url: str | None = Field(None, repr=False)
    origin: str
    supabase_url: str
    public_key: str = Field(min_length=1, repr=False)
    service_key: str = Field(min_length=1, repr=False)
    bucket: str = Field(pattern="^[a-z0-9-]{3,60}$")
    session_minutes: int = Field(480, gt=0, le=1440)
    max_bytes: PositiveInt = 5242880
    max_pixels: PositiveInt = 16000000
    max_side: PositiveInt = 8192
    target_bytes: PositiveInt = 450000
    max_photos: PositiveInt = 1

    def model_post_init(self, context):
        origin = urlsplit(self.origin)
        local = ("localhost", "127.0.0.1")
        if (
            not origin.hostname
            or origin.username
            or self.origin != f"{origin.scheme}://{origin.netloc}"
            or (
                origin.scheme != "https"
                and not (
                    origin.scheme == "http"
                    and self.mode != "production"
                    and (origin.hostname in local or self.mode == "test")
                )
            )
        ):
            raise ValueError("Origen inválido")
        if self.mode == "test" and self.supabase_url != "https://test.invalid":
            raise ValueError("Pruebas sin proveedor remoto")
        if self.mode == "production" and self.migration_url:
            raise ValueError("No incluir credenciales administrativas en Render")
        project = urlsplit(self.supabase_url)
        if (
            not project.hostname
            or project.username
            or self.supabase_url != "https://" + project.netloc
            or self.public_key == self.service_key
        ):
            raise ValueError("Configuración de proveedor inválida")
        if not self.supabase_url.startswith("https://") or self.supabase_url.endswith(
            "/"
        ):
            raise ValueError("Proyecto inválido")
        for value in filter(None, [self.database_url, self.migration_url]):
            url = make_url(value)
            if (
                url.drivername != "postgresql+psycopg"
                or not url.host
                or (
                    (url.host not in local or self.mode == "production")
                    and url.query.get("sslmode") != "verify-full"
                )
            ):
                raise ValueError(
                    "Se requiere PostgreSQL y TLS verificado para conexiones remotas"
                )
            if self.mode == "test" and url.host not in local:
                raise ValueError("Solo PostgreSQL temporal local")
