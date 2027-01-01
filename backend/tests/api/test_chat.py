from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import chat
from app.auth.dependencies import AuthenticatedUser, get_current_user
from app.database.session import get_session


def make_app() -> tuple[FastAPI, AuthenticatedUser]:
    user = AuthenticatedUser(id=uuid4(), email="analyst@driftwood.com")
    app = FastAPI()
    app.include_router(chat.router)

    async def session_dependency():
        yield object()

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_session] = session_dependency
    return app, user


def test_create_thread_uses_verified_user_and_returns_summary(monkeypatch) -> None:
    app, user = make_app()
    now = datetime.now(UTC)
    calls = []

    async def create_thread(session, request_user, request):
        calls.append((session, request_user, request.title))
        return SimpleNamespace(
            id=uuid4(), title=request.title, created_at=now, updated_at=now
        )

    monkeypatch.setattr(chat.chats, "create_thread", create_thread)

    with TestClient(app) as client:
        response = client.post(
            "/threads", json={"title": "Quarterly review", "user_id": str(uuid4())}
        )

    assert response.status_code == 201
    assert response.json()["title"] == "Quarterly review"
    assert calls[0][1] == user


def test_create_thread_rejects_blank_title() -> None:
    app, _ = make_app()

    with TestClient(app) as client:
        response = client.post("/threads", json={"title": "   "})

    assert response.status_code == 422


def test_list_and_delete_thread_routes_use_verified_identity(monkeypatch) -> None:
    app, user = make_app()
    now = datetime.now(UTC)
    thread_id = uuid4()
    calls = []

    async def list_threads(session, request_user):
        calls.append(("list", request_user))
        return [
            SimpleNamespace(
                id=thread_id,
                title="Quarterly review",
                created_at=now,
                updated_at=now,
            )
        ]

    async def delete_thread(session, request_user, requested_id):
        calls.append(("delete", request_user, requested_id))

    monkeypatch.setattr(chat.chats, "list_threads", list_threads)
    monkeypatch.setattr(chat.chats, "delete_thread", delete_thread)

    with TestClient(app) as client:
        listed = client.get("/threads")
        deleted = client.delete(f"/threads/{thread_id}")

    assert listed.status_code == 200
    assert listed.json()[0]["id"] == str(thread_id)
    assert deleted.status_code == 204
    assert calls == [("list", user), ("delete", user, thread_id)]


def test_load_thread_returns_ordered_message_and_citation_shape(monkeypatch) -> None:
    app, _ = make_app()
    thread_id = uuid4()
    now = datetime.now(UTC)
    chunk_id = uuid4()
    message = SimpleNamespace(
        id=uuid4(),
        role="assistant",
        content="A cited answer.",
        created_at=now,
        usage_metadata={"input_tokens": 12},
        citations=[
            SimpleNamespace(
                id=uuid4(),
                citation_index=0,
                chunk_id=chunk_id,
                excerpt="Source passage",
                metadata_json={"ticker": "DWC"},
            )
        ],
    )
    thread = SimpleNamespace(
        id=thread_id,
        title="Quarterly review",
        created_at=now,
        updated_at=now,
        messages=[message],
    )

    async def get_thread(session, request_user, requested_id):
        assert requested_id == thread_id
        return thread

    monkeypatch.setattr(chat.chats, "get_thread", get_thread)

    with TestClient(app) as client:
        response = client.get(f"/threads/{thread_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["messages"][0]["usage_metadata"] == {"input_tokens": 12}
    assert payload["messages"][0]["citations"][0]["metadata"] == {"ticker": "DWC"}
