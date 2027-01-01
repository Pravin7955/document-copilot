from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ThreadCreate(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=255)

    @field_validator("title", mode="before")
    @classmethod
    def trim_title(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class CitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    citation_index: int
    chunk_id: UUID
    excerpt: str
    metadata: dict[str, Any] = Field(validation_alias="metadata_json")


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    usage_metadata: dict[str, Any] | None
    citations: list[CitationResponse]


class ThreadSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ThreadDetail(ThreadSummary):
    messages: list[MessageResponse]


class CitationInput(BaseModel):
    chunk_id: UUID
    excerpt: str
    metadata: dict[str, Any]


class CompletedTurnInput(BaseModel):
    """Internal persistence payload for a successfully completed assistant turn."""

    user_content: str
    assistant_content: str
    citations: list[CitationInput] = Field(default_factory=list)
    usage_metadata: dict[str, Any] | None = None
