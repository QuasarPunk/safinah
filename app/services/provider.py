from uuid import UUID

import httpx
from fastapi import HTTPException


class Provider:
    def __init__(self, settings):
        self.settings = settings

    def request(self, method, path, admin=True, **kwargs):
        key = self.settings.service_key if admin else self.settings.public_key
        headers = {"apikey": key}
        if key.startswith("eyJ"):
            headers["Authorization"] = "Bearer " + key
        if "content" in kwargs:
            headers["Content-Type"] = "image/webp"
        try:
            response = httpx.request(
                method,
                self.settings.supabase_url + path,
                headers=headers,
                timeout=8,
                trust_env=False,
                **kwargs,
            )
            if not admin and response.status_code in (400, 401, 403, 429):
                raise HTTPException(401, "Credenciales inválidas")
            response.raise_for_status()
            if path.startswith("/auth"):
                data = response.json()
                return (
                    UUID((data if admin else data["user"])["id"])
                    if method != "DELETE"
                    else None
                )
            return response.content
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise HTTPException(502, "Servicio externo no disponible") from None

    def authenticate(self, alias, password):
        return self.request(
            "POST",
            "/auth/v1/token?grant_type=password",
            False,
            json={"email": alias, "password": password},
        )

    def create(self, alias, password):
        return self.request(
            "POST",
            "/auth/v1/admin/users",
            json={"email": alias, "password": password, "email_confirm": True},
        )

    def reset(self, key, password):
        return self.request(
            "PUT", f"/auth/v1/admin/users/{key}", json={"password": password}
        )

    def storage(self, method, path, **kwargs):
        prefix = "authenticated/" if method == "GET" else ""
        route = f"/storage/v1/object/{prefix}{self.settings.bucket}/{path}"
        try:
            return self.request(method, route, **kwargs)
        except HTTPException:
            if method != "GET":
                raise
            return self.request(method, route, **kwargs)
