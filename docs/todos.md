# Document Copilot Implementation Checklist

## Recommended build order

Start with the backend and data foundations, not a full frontend.

1. Scaffold backend and database infrastructure.
2. Add authentication and the chat data model.
3. Build and verify ingestion so the retrieval corpus exists.
4. Build hybrid retrieval and grounding checks.
5. Add the streamed chat endpoint.
6. Build the frontend login and chat experience against that API.
7. Run end-to-end, security, reliability, deployment, and pilot checks.

The frontend can begin its shell, routing, environment, and login setup after the first API contracts are stable. Do not build the complete UI around an endpoint or persistence shape that has not been verified.

## 0. Confirm prerequisites and project setup

- [x] Install Python 3.12+, uv, Node.js 20+, and pnpm.
- [x] Configure a minimum pnpm release age of 7 days in `.npmrc`.
- [x] Create the Supabase project and capture the URL, anon key, service-role key, and direct database URL.
- [x] Create the OpenAI API key and embedding model configuration.
- [x] Create local environment files for backend and frontend.
- [x] Configure the SEC EDGAR user agent in `data/download.py`.
- [x] Read `AGENTS.md`, `backend/AGENTS.md`, and `frontend/AGENTS.md` before implementation.
- [x] Confirm every downloaded SEC payload remains gitignored.

**Exit criterion:** local commands can run without credentials being exposed in source or Git.

## 1. Scaffold the FastAPI backend

- [x] Initialize the Python project with uv in `backend/`.
- [x] Add FastAPI, Uvicorn, Pydantic settings, httpx, SQLAlchemy, Alembic, Supabase, OpenAI, PydanticAI, and structlog dependencies.
- [x] Add `app/main.py` and `app/config.py`.
- [x] Create one validated settings module for all backend environment variables.
- [x] Add fail-fast startup validation for required settings.
- [x] Add a health endpoint.
- [x] Configure structured logging.
- [x] Configure CORS for the local and deployed frontend origins.
- [x] Add pytest and ruff configuration.
- [x] Verify unit tests and linting run locally.

**Exit criterion:** `uv run uvicorn app.main:app --reload` serves the health endpoint and the configuration fails clearly when required variables are absent.

## 2. Scaffold the Vite frontend foundation

- [x] Create the React, Vite, and strict TypeScript project with pnpm.
- [x] Configure Tailwind CSS v4 and `@/*` alias for shadcn/ui.
- [x] Initialize shadcn/ui with its CLI.
- [x] Add React Router.
- [x] Create `src/lib/env.ts`, `src/lib/supabase.ts`, `src/lib/http.ts`, and `src/lib/api.ts`.
- [x] Add the `@/*` import alias.
- [x] Configure API error types and network-versus-HTTP error handling.
- [x] Add a basic signed-out and signed-in app shell.
- [x] Verify TypeScript and lint checks pass.

**Exit criterion:** the frontend starts locally and can validate all required environment variables.

## 3. Create the database schema

- [x] Initialize SQLAlchemy and Alembic in `backend/`.
- [x] Add SQLAlchemy models for users, chat threads, chat messages, message citations, source documents, and document chunks.
- [x] Add chunk metadata for ticker, company, filing type, filing date, year, accession number, page, section, and source offsets.
- [x] Add an `embedding vector(1536)` column or the selected embedding model's exact dimensions.
- [x] Add generated or maintained full-text search vectors.
- [x] Create HNSW/GIN indexes and required Supabase/Postgres operations explicitly in migrations.
- [x] Enable and configure row-level security policies for user-owned chat data.
- [x] Add foreign keys and cascade behavior for user chat records.
- [x] Generate and review the initial Alembic migration.
- [x] Apply it using the Supabase direct/session database URL.

**Exit criterion:** a clean database upgrade creates every table and index, and a clean downgrade or rebuild is understood and repeatable.

## 4. Add authentication

- [x] Add the Supabase browser auth client.
- [x] Implement email sign-up, login, sign-out, and email-confirmation feedback.
- [x] Redirect signed-out users to login and protect app routes.
- [x] Add `Authorization: Bearer <supabase_access_token>` to backend API calls.
- [x] Implement `get_current_user` in FastAPI.
- [x] Reject missing, expired, or invalid tokens with `401`.
- [x] Derive user identity and email from the verified token; enforce the optional email-domain setting.
- [x] Configure hosted Supabase Auth sign-up, email confirmation, redirect URLs, and the optional domain hook.
- [x] Test protected routes without valid credentials.

**Exit criterion:** users can sign up and sign in, and only confirmed users matching the configured domain can pass protected backend routes. An empty domain setting allows any confirmed email domain.

## 5. Implement chat persistence APIs

- [x] Add routes for listing, creating, loading, and deleting chat threads.
- [x] Add route models for thread and message payloads.
- [x] Persist user messages and final assistant messages in order.
- [x] Persist normalized citation records with assistant messages.
- [x] Persist usage metadata where it is available.
- [x] Derive every chat record's owner from the authenticated user, never from client-supplied user IDs.
- [x] Return `403` when a user requests another user's thread.
- [x] Prevent a user from reading, modifying, or deleting another user's data.
- [x] Add `404` handling for missing threads.
- [x] Add `422` handling for invalid request payloads.
- [x] Add focused database unit or integration tests.

**Exit criterion:** an authenticated user can create a thread, reload it, and see its messages after a backend restart.

## 6. Build the SEC ingestion pipeline

- [ ] Use the existing downloader or add an ingestion entrypoint for SEC EDGAR filings.
- [ ] Validate source URL, ticker, company, filing type, filing date, accession number, and year.
- [ ] Convert downloaded filings to normalized Markdown.
- [ ] Store the normalized document and source metadata in `source_documents`.
- [ ] Split documents into retrieval-ready chunks with page or section metadata.
- [ ] Preserve source offsets or enough metadata to recover the cited passage.
- [ ] Embed chunks with the configured OpenAI embedding model.
- [ ] Store embeddings and full-text search data in `document_chunks`.
- [ ] Make ingestion repeatable and avoid duplicate documents or chunks.
- [ ] Add ingestion unit tests for parsing, metadata, deduplication, and chunk boundaries.

**Exit criterion:** the 2021-2025 sample filings for Apple, Amazon, Alphabet, Microsoft, and NVIDIA can be ingested and re-ingested safely.

## 7. Build hybrid retrieval

- [ ] Embed each user query.
- [ ] Query `document_chunks.embedding` with pgvector.
- [ ] Query `document_chunks.search_vector` with PostgreSQL full-text search.
- [ ] Fuse semantic and lexical ranked lists with Reciprocal Rank Fusion in Python.
- [ ] Apply bounded result limits.
- [ ] Fetch source document metadata and neighboring chunks for the selected passages.
- [ ] Add filtering for company, filing type, and filing year where the request supports it.
- [ ] Keep retrieval independent from PydanticAI so it can be tested directly.
- [ ] Add retrieval tests with known passages.
- [ ] Record retrieval failures clearly instead of silently returning an empty answer.

**Exit criterion:** retrieval returns the correct filing, page or section, and underlying passage for representative cross-year questions.

## 8. Add typed grounding and citation enforcement

- [ ] Define Pydantic models for citations, source passages, and grounded answers.
- [ ] Implement bounded retrieval tools: `search_filings`, `read_chunk`, and `read_surrounding_chunks`.
- [ ] Add PydanticAI agent dependencies and typed output.
- [ ] Encode the no-invention, cite-every-fact, and insufficiency rules in agent instructions.
- [ ] Reject citations that do not map to retrieved passages.
- [ ] Require at least one citation unless the answer explicitly says evidence is insufficient.
- [ ] Include company, filing, date, page or section, and excerpt in citation metadata.
- [ ] Return a controlled failure for grounding validation failures.
- [ ] Add unit tests for extraction, citation mapping, insufficient evidence, and unsupported claims.
- [ ] Add integration tests for representative grounded and ungrounded prompts.

**Exit criterion:** unsupported prompts produce an evidence insufficiency response rather than invented facts or recommendations.

## 9. Implement streamed chat

- [ ] Add `POST /chat/stream` with Supabase bearer authentication.
- [ ] Translate the AI SDK UI message format into internal Pydantic message types.
- [ ] Add the chat orchestrator for retrieval, generation, validation, streaming, and persistence.
- [ ] Emit AI SDK-compatible text delta events.
- [ ] Emit structured citation and source passage events.
- [ ] Emit clear events for `401`, `403`, `404`, `422`, `502`, and unexpected failures.
- [ ] Persist only a complete successful run unless partial persistence is separately designed.
- [ ] Add a stub assistant mode for frontend contract testing if useful, without weakening production grounding.
- [ ] Add streaming tests that verify event order and final persistence.

**Exit criterion:** the backend streams a grounded answer and persists the thread, messages, citations, and usage metadata.

## 10. Build the chat frontend

- [ ] Add email sign-in and sign-out screens.
- [ ] Add route protection for chat pages.
- [ ] Add thread list and thread creation.
- [ ] Load existing messages from FastAPI.
- [ ] Configure the AI SDK chat transport for FastAPI streaming.
- [ ] Render text, loading state, streaming status, and errors.
- [ ] Render citations with filing, date, company, and page or section.
- [ ] Add one-click source passage expansion or source navigation.
- [ ] Add an authenticated source-document or passage read API and return `404` for missing documents or passages.
- [ ] Add empty chat and no-retrieval-evidence states.
- [ ] Render friendly network, authentication, and server failures.
- [ ] Verify responsive layout and keyboard behavior manually.

**Exit criterion:** an analyst can sign in, create or reopen a thread, ask a filing question, stream an answer, and verify its passage in the browser.

## 11. Add trust and quality checks

- [ ] Define a fixed set of client questions and expected evidence.
- [ ] Test cross-year comparisons and company/filing filters.
- [ ] Test missing evidence and unknown company or filing behavior.
- [ ] Test citation coverage for every factual claim.
- [ ] Test rejection of investment recommendations and stock picks.
- [ ] Test supplier concentration, AI, risk, geography, and financial metric questions.
- [ ] Review the retrieval corpus for stale, duplicate, or malformed chunks.
- [ ] Measure response latency and retrieval relevance.
- [ ] Log errors and grounding failures without logging secrets or bearer tokens.
- [ ] Document known limitations and unsupported questions.

**Exit criterion:** the pilot group receives cited answers with no known hallucinated claims in the representative test set.

## 12. Prepare deployment

- [ ] Create a Railway backend service and configure Uvicorn.
- [ ] Create a Railway frontend static-build service.
- [ ] Configure backend and frontend environment variables.
- [ ] Set allowed CORS origins to the deployed frontend URL.
- [ ] Run all Alembic migrations against the deployed Supabase database.
- [ ] Verify the frontend uses only the Supabase anon key.
- [ ] Verify service-role credentials exist only in the backend environment.
- [ ] Add health, startup, and basic runtime logs.
- [ ] Test sign-in, chat persistence, streaming, and source display in deployed environments.
- [ ] Add a rollback plan for migrations and deployments.

**Exit criterion:** the app is reachable on Railway and works against hosted Supabase and OpenAI.

## 13. Run the analyst pilot

- [ ] Create accounts for 5 senior analysts.
- [ ] Restrict access to the approved Driftwood pilot cohort.
- [ ] Provide a short analyst usage guide and example questions.
- [ ] Collect time saved per analyst per week.
- [ ] Collect wrong-answer, missing-source, citation, and usability feedback.
- [ ] Fix any groundedness or citation defects before firm-wide rollout.
- [ ] Compare pilot feedback against the 3-hours-per-week-per-analyst target.

**Exit criterion:** all pilot success criteria are met and the pilot data supports a firm-wide rollout decision.
