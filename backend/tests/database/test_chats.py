from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.schemas.chat import CitationInput, CompletedTurnInput
from app.auth.dependencies import AuthenticatedUser
from app.database import chats
from app.database.models.chat_message import ChatMessage
from app.database.models.message_citation import MessageCitation


def make_user() -> AuthenticatedUser:
    return AuthenticatedUser(id=uuid4(), email="analyst@driftwood.com")


@pytest.mark.parametrize(
    ("owner_id", "expected_status"),
    [(None, 404), (uuid4(), 403)],
)
def test_get_thread_rejects_missing_or_foreign_thread(
    owner_id, expected_status
) -> None:
    async def check() -> None:
        user = make_user()
        session = SimpleNamespace(
            execute=AsyncMock(
                return_value=SimpleNamespace(scalar_one_or_none=lambda: owner_id)
            )
        )

        with pytest.raises(HTTPException) as error:
            await chats.get_thread(session, user, uuid4())

        assert error.value.status_code == expected_status
        session.execute.assert_awaited_once()

    import asyncio

    asyncio.run(check())


def test_persist_completed_turn_orders_messages_and_citations() -> None:
    async def check() -> None:
        user = make_user()
        thread_id = uuid4()
        chunk_id = uuid4()
        thread = SimpleNamespace(id=thread_id, user_id=user.id)
        results = iter(
            [
                SimpleNamespace(scalar_one_or_none=lambda: user.id),
                SimpleNamespace(scalar_one_or_none=lambda: thread),
                SimpleNamespace(scalar_one=lambda: 3),
                SimpleNamespace(),
            ]
        )
        session = SimpleNamespace(
            execute=AsyncMock(side_effect=lambda *_args, **_kwargs: next(results)),
            add_all=Mock(),
            add=Mock(),
            commit=AsyncMock(),
        )
        messages: list[ChatMessage] = []

        async def flush() -> None:
            messages.extend(session.add_all.call_args.args[0])
            for message in messages:
                message.id = uuid4()

        session.flush = AsyncMock(side_effect=flush)
        turn = CompletedTurnInput(
            user_content="Compare the filings",
            assistant_content="The filings report different results.",
            citations=[
                CitationInput(
                    chunk_id=chunk_id,
                    excerpt="Reported results",
                    metadata={"ticker": "DWC"},
                )
            ],
            usage_metadata={"input_tokens": 12, "output_tokens": 8},
        )

        user_message, assistant_message = await chats.persist_completed_turn(
            session, user, thread_id, turn
        )

        assert (user_message.role, user_message.position) == ("user", 4)
        assert (assistant_message.role, assistant_message.position) == (
            "assistant",
            5,
        )
        assert assistant_message.usage_metadata == turn.usage_metadata
        citation = session.add.call_args.args[0]
        assert isinstance(citation, MessageCitation)
        assert citation.message_id == assistant_message.id
        assert citation.chunk_id == chunk_id
        assert citation.metadata_json == {"ticker": "DWC"}
        session.commit.assert_awaited_once()

    import asyncio

    asyncio.run(check())
