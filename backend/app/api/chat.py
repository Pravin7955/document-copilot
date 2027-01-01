from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.chat import ThreadCreate, ThreadDetail, ThreadSummary
from app.auth.dependencies import AuthenticatedUser, get_current_user
from app.database import chats
from app.database.session import get_session

router = APIRouter(tags=["chat threads"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


@router.get("/threads", response_model=list[ThreadSummary])
async def list_user_threads(
    session: SessionDep, user: CurrentUserDep
) -> list[ThreadSummary]:
    return await chats.list_threads(session, user)


@router.post(
    "/threads", response_model=ThreadSummary, status_code=status.HTTP_201_CREATED
)
async def create_user_thread(
    request: ThreadCreate, session: SessionDep, user: CurrentUserDep
) -> ThreadSummary:
    return await chats.create_thread(session, user, request)


@router.get("/threads/{thread_id}", response_model=ThreadDetail)
async def load_user_thread(
    thread_id: UUID, session: SessionDep, user: CurrentUserDep
) -> ThreadDetail:
    return await chats.get_thread(session, user, thread_id)


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_thread(
    thread_id: UUID, session: SessionDep, user: CurrentUserDep
) -> Response:
    await chats.delete_thread(session, user, thread_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
