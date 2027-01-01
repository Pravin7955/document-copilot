from __future__ import annotations

from typing import Annotated
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ValidationError

from app.config import settings

bearer_scheme = HTTPBearer(auto_error=False)


class SupabaseAuthUser(BaseModel):
    id: UUID
    email: str
    email_confirmed_at: str | None = None
    confirmed_at: str | None = None


class AuthenticatedUser(BaseModel):
    id: UUID
    email: str


async def fetch_supabase_user(
    token: str, client: httpx.AsyncClient
) -> SupabaseAuthUser:
    response = await client.get(
        f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
        headers={
            "apikey": settings.supabase_anon_key,
            "Authorization": f"Bearer {token}",
        },
    )

    if response.status_code in {400, 401, 403}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not response.is_success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth could not verify the access token",
        )

    try:
        return SupabaseAuthUser.model_validate(response.json())
    except (ValueError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth returned an invalid user response",
        ) from None


async def verify_access_token(token: str) -> SupabaseAuthUser:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            return await fetch_supabase_user(token, client)
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth is unavailable",
        ) from None


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await verify_access_token(credentials.credentials)
    if user.email_confirmed_at is None and user.confirmed_at is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Confirm your email address before using Document Copilot",
        )

    allowed_domain = settings.allowed_email_domain
    if allowed_domain is not None:
        email_domain = user.email.rpartition("@")[2].casefold()
        if email_domain != allowed_domain:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This email domain is not allowed",
            )

    return AuthenticatedUser(id=user.id, email=user.email)
