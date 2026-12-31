# Backend

FastAPI service for Document Copilot. Run commands from `backend/`.

## Setup

```powershell
uv sync
Copy-Item .env.example .env
```

Fill in the required Supabase, database, and LLM settings in `.env`. Keep this file private and out of Git.

## Run

With the backend virtual environment activated:

```powershell
uvicorn app.main:app --reload
```

Or run it through uv:

```powershell
uv run uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the API docs. The health check is at `/health`.

## Maintain

```powershell
uv run pytest
uv run ruff check app tests
uv add <package>       # add a dependency
uv remove <package>    # remove a dependency
```

Use `uv sync` to install the dependencies declared in `pyproject.toml`.
