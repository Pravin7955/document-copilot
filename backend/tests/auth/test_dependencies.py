from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.auth import dependencies
from app.auth.dependencies import AuthenticatedUser, SupabaseAuthUser
from app.config import settings


def protected_app() -> FastAPI:
    app = FastAPI()

    @app.get("/protected")
    async def protected(
        user: AuthenticatedUser = Depends(dependencies.get_current_user),
    ) -> dict[str, str]:
        return {"id": str(user.id), "email": user.email}

    return app


def confirmed_user(email: str = "analyst@driftwood.com") -> SupabaseAuthUser:
    return SupabaseAuthUser(
        id=uuid4(),
        email=email,
        email_confirmed_at=datetime(2026, 1, 1, tzinfo=UTC).isoformat(),
    )


def test_protected_route_rejects_missing_token() -> None:
    with TestClient(protected_app()) as client:
        response = client.get("/protected")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_protected_route_rejects_invalid_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def verify_access_token(token: str) -> SupabaseAuthUser:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")

    monkeypatch.setattr(dependencies, "verify_access_token", verify_access_token)

    with TestClient(protected_app()) as client:
        response = client.get(
            "/protected", headers={"Authorization": "Bearer bad-token"}
        )

    assert response.status_code == 401


def test_protected_route_returns_verified_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    user = confirmed_user()

    async def verify_access_token(token: str) -> SupabaseAuthUser:
        assert token == "valid-token"
        return user

    monkeypatch.setattr(dependencies, "verify_access_token", verify_access_token)
    monkeypatch.setattr(settings, "allowed_email_domain", "driftwood.com")

    with TestClient(protected_app()) as client:
        response = client.get(
            "/protected", headers={"Authorization": "Bearer valid-token"}
        )

    assert response.status_code == 200
    assert response.json() == {"id": str(user.id), "email": user.email}


def test_protected_route_allows_any_confirmed_domain_when_unrestricted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = confirmed_user("analyst@example.org")

    async def verify_access_token(token: str) -> SupabaseAuthUser:
        return user

    monkeypatch.setattr(dependencies, "verify_access_token", verify_access_token)
    monkeypatch.setattr(settings, "allowed_email_domain", None)

    with TestClient(protected_app()) as client:
        response = client.get(
            "/protected", headers={"Authorization": "Bearer valid-token"}
        )

    assert response.status_code == 200
    assert response.json()["email"] == user.email


def test_protected_route_rejects_disallowed_domain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def verify_access_token(token: str) -> SupabaseAuthUser:
        return confirmed_user("analyst@example.org")

    monkeypatch.setattr(dependencies, "verify_access_token", verify_access_token)
    monkeypatch.setattr(settings, "allowed_email_domain", "driftwood.com")

    with TestClient(protected_app()) as client:
        response = client.get(
            "/protected", headers={"Authorization": "Bearer valid-token"}
        )

    assert response.status_code == 403


def test_protected_route_rejects_unconfirmed_email(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def verify_access_token(token: str) -> SupabaseAuthUser:
        return SupabaseAuthUser(id=uuid4(), email="analyst@driftwood.com")

    monkeypatch.setattr(dependencies, "verify_access_token", verify_access_token)
    monkeypatch.setattr(settings, "allowed_email_domain", None)

    with TestClient(protected_app()) as client:
        response = client.get(
            "/protected", headers={"Authorization": "Bearer valid-token"}
        )

    assert response.status_code == 403


def test_supabase_rejects_invalid_token() -> None:
    async def check() -> None:
        transport = httpx.MockTransport(
            lambda request: httpx.Response(401, json={"message": "invalid token"})
        )
        async with httpx.AsyncClient(transport=transport) as client:
            with pytest.raises(HTTPException) as error:
                await dependencies.fetch_supabase_user("bad-token", client)

        assert error.value.status_code == 401

    asyncio.run(check())


def test_supabase_failure_returns_bad_gateway() -> None:
    async def check() -> None:
        transport = httpx.MockTransport(
            lambda request: httpx.Response(503, json={"message": "unavailable"})
        )
        async with httpx.AsyncClient(transport=transport) as client:
            with pytest.raises(HTTPException) as error:
                await dependencies.fetch_supabase_user("valid-token", client)

        assert error.value.status_code == 502

    asyncio.run(check())


def test_supabase_network_error_returns_bad_gateway(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FailingAsyncClient:
        async def __aenter__(self) -> FailingAsyncClient:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, *args: object, **kwargs: object) -> httpx.Response:
            raise httpx.ConnectError("connection failed")

    monkeypatch.setattr(
        dependencies.httpx,
        "AsyncClient",
        lambda **kwargs: FailingAsyncClient(),
    )

    async def check() -> None:
        with pytest.raises(HTTPException) as error:
            await dependencies.verify_access_token("valid-token")

        assert error.value.status_code == 502

    asyncio.run(check())
