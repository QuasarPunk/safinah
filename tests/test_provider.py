"""Contratos HTTP simulados sin conexión con Supabase."""

from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from app.services.provider import Provider


def test_adapter(monkeypatch):
    settings = SimpleNamespace(
        supabase_url="https://test.invalid",
        bucket="private",
        public_key="public",
        service_key="admin",
    )
    provider = Provider(settings)
    uid = uuid4()
    alias = f"{uuid4().hex}@example.invalid"
    password = str(uuid4())

    def request(method, url, headers, **kwargs):
        req = httpx.Request(method, url)
        login = url.endswith("/token?grant_type=password")
        assert headers["apikey"] == ("public" if login else "admin")
        assert kwargs["timeout"] == 8
        if "/auth/" in url:
            if method == "POST" and not login:
                assert kwargs["json"]["email_confirm"]
            if login:
                assert kwargs["json"]["email"] == alias
            data = {"id": str(uid)}
            return httpx.Response(
                200, request=req, json={"user": data} if login else data
            )
        assert "/storage/v1/object/" in url
        if method == "GET":
            assert url.endswith("/authenticated/private/key")
        if method == "POST":
            assert headers["Content-Type"] == "image/webp"
        return httpx.Response(200, request=req, content=b"ok")

    monkeypatch.setattr(httpx, "request", request)
    assert (
        provider.create(alias, password)
        == provider.authenticate(alias, password)
        == uid
    )
    assert provider.reset(uid, str(uuid4())) == uid
    provider.storage("POST", "key", content=b"fake")
    assert provider.storage("GET", "key") == b"ok"
    provider.storage("DELETE", "key")

    def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("external")

    monkeypatch.setattr(httpx, "request", timeout)
    with pytest.raises(HTTPException) as error:
        provider.storage("GET", "key")
    assert error.value.status_code == 502
