from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.schemas.chat import CompletedTurnInput, ThreadCreate
from app.auth.dependencies import AuthenticatedUser
from app.database.models.chat_message import ChatMessage
from app.database.models.chat_thread import ChatThread
from app.database.models.message_citation import MessageCitation
from app.database.models.user import User


async def list_threads(session: AsyncSession, user: AuthenticatedUser) -> list[ChatThread]:
    result = await session.execute(
        select(ChatThread)
        .where(ChatThread.user_id == user.id)
        .order_by(ChatThread.updated_at.desc(), ChatThread.created_at.desc())
    )
    return list(result.scalars().all())


async def create_thread(
    session: AsyncSession, user: AuthenticatedUser, request: ThreadCreate
) -> ChatThread:
    await session.execute(
        insert(User)
        .values(id=user.id, email=user.email)
        .on_conflict_do_update(
            index_elements=[User.id],
            set_={"email": user.email, "updated_at": func.now()},
        )
    )
    thread = ChatThread(user_id=user.id, title=request.title)
    session.add(thread)
    await session.commit()
    await session.refresh(thread)
    return thread


async def get_thread(
    session: AsyncSession,
    user: AuthenticatedUser,
    thread_id: UUID,
    *,
    lock: bool = False,
) -> ChatThread:
    ownership_query = select(ChatThread.user_id).where(ChatThread.id == thread_id)
    if lock:
        ownership_query = ownership_query.with_for_update()
    owner_result = await session.execute(ownership_query)
    owner_id = owner_result.scalar_one_or_none()
    if owner_id is None:
        raise HTTPException(status_code=404, detail="Chat thread not found")
    if owner_id != user.id:
        raise HTTPException(status_code=403, detail="This chat thread belongs to another user")

    result = await session.execute(
        select(ChatThread)
        .options(
            selectinload(ChatThread.messages).selectinload(ChatMessage.citations)
        )
        .where(ChatThread.id == thread_id)
    )
    thread = result.scalar_one_or_none()
    if thread is None:
        raise HTTPException(status_code=404, detail="Chat thread not found")
    return thread


async def delete_thread(
    session: AsyncSession, user: AuthenticatedUser, thread_id: UUID
) -> None:
    thread = await get_thread(session, user, thread_id, lock=True)
    await session.delete(thread)
    await session.commit()


async def persist_completed_turn(
    session: AsyncSession,
    user: AuthenticatedUser,
    thread_id: UUID,
    turn: CompletedTurnInput,
) -> tuple[ChatMessage, ChatMessage]:
    await get_thread(session, user, thread_id, lock=True)
    result = await session.execute(
        select(func.coalesce(func.max(ChatMessage.position), -1)).where(
            ChatMessage.thread_id == thread_id
        )
    )
    first_position = result.scalar_one() + 1

    user_message = ChatMessage(
        thread_id=thread_id,
        position=first_position,
        role="user",
        content=turn.user_content,
    )
    assistant_message = ChatMessage(
        thread_id=thread_id,
        position=first_position + 1,
        role="assistant",
        content=turn.assistant_content,
        usage_metadata=turn.usage_metadata,
    )
    session.add_all([user_message, assistant_message])
    await session.flush()

    for citation_index, citation in enumerate(turn.citations):
        session.add(
            MessageCitation(
                message_id=assistant_message.id,
                citation_index=citation_index,
                chunk_id=citation.chunk_id,
                excerpt=citation.excerpt,
                metadata_json=citation.metadata,
            )
        )

    await session.execute(
        update(ChatThread)
        .where(ChatThread.id == thread_id)
        .values(updated_at=func.now())
    )
    await session.commit()
    return user_message, assistant_message
