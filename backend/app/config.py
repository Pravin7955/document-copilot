from pathlib import Path
from typing import Annotated, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    database_url: str
    allowed_email_domain: str | None = None

    openai_api_key: str | None = None
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimensions: int = Field(default=1536, gt=0)

    # Alternatively, you can use Google Gemini for embeddings instead of OpenAI. 
    # If you want to use Google Gemini, set the GOOGLE_API_KEY environment variable 
    # and optionally override the embedding model and dimensions.
    google_api_key: str | None = None
    google_embedding_model: str = "gemini-embedding-001"
    google_embedding_dimensions: int = Field(default=1536, gt=0)

    @model_validator(mode="after")
    def require_at_least_one_api_key(self) -> Self:
        """
        Ensure that at least one of the API keys (OpenAI or Google) is provided.
        Raises ValueError if neither is provided.
        """
        has_openai = bool(self.openai_api_key and self.openai_api_key.strip())
        has_google = bool(self.google_api_key and self.google_api_key.strip())
        if not (has_openai or has_google):
            raise ValueError(
                "At least one of 'openai_api_key' or 'google_api_key' must be provided."
            )
        return self
    
    allowed_origins: Annotated[list[str], NoDecode]

    @field_validator("allowed_email_domain", mode="before")
    @classmethod
    def normalize_allowed_email_domain(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None

        domain = value.strip().casefold()
        if "@" in domain:
            raise ValueError("ALLOWED_EMAIL_DOMAIN must be a domain without @")
        return domain

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        else:
            origins = [origin.strip() for origin in value if origin.strip()]

        if not origins:
            raise ValueError("ALLOWED_ORIGINS must contain at least one origin")
        return origins


settings = Settings()
