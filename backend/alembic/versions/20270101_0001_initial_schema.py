"""Create the initial Document Copilot schema."""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision = "20270101_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["id"],
            ["auth.users.id"],
            name="fk_users_id_auth_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )

    op.create_table(
        "chat_threads",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "title", sa.String(length=255), server_default="New chat", nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["public.users.id"],
            name="fk_chat_threads_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )

    op.create_table(
        "source_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticker", sa.String(length=10), nullable=False),
        sa.Column("company", sa.String(length=255), nullable=False),
        sa.Column("filing_type", sa.String(length=16), nullable=False),
        sa.Column("filing_date", sa.Date(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("accession_number", sa.String(length=20), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("normalized_content", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "accession_number", name="uq_source_documents_accession_number"
        ),
        schema="public",
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("thread_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("message_data", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("usage_metadata", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["thread_id"],
            ["public.chat_threads.id"],
            name="fk_chat_messages_thread_id_chat_threads",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("thread_id", "position", name="uq_chat_messages_thread_position"),
        schema="public",
    )

    op.create_table(
        "document_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("embedding", Vector(1536), nullable=False),
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('english', content)", persisted=True),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["public.source_documents.id"],
            name="fk_document_chunks_document_id_source_documents",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "document_id", "chunk_index", name="uq_document_chunks_document_index"
        ),
        schema="public",
    )

    op.create_table(
        "message_citations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("message_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("citation_index", sa.Integer(), nullable=False),
        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["public.chat_messages.id"],
            name="fk_message_citations_message_id_chat_messages",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["chunk_id"],
            ["public.document_chunks.id"],
            name="fk_message_citations_chunk_id_document_chunks",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "message_id", "citation_index", name="uq_message_citations_message_index"
        ),
        schema="public",
    )

    op.create_index(
        "ix_chat_threads_user_id", "chat_threads", ["user_id"], schema="public"
    )
    op.create_index(
        "ix_chat_messages_thread_id", "chat_messages", ["thread_id"], schema="public"
    )
    op.create_index(
        "ix_source_documents_ticker", "source_documents", ["ticker"], schema="public"
    )
    op.create_index(
        "ix_document_chunks_document_id",
        "document_chunks",
        ["document_id"],
        schema="public",
    )
    op.create_index(
        "ix_message_citations_message_id",
        "message_citations",
        ["message_id"],
        schema="public",
    )

    op.execute(
        "CREATE INDEX ix_document_chunks_embedding_hnsw "
        "ON public.document_chunks USING hnsw (embedding vector_cosine_ops)"
    )
    op.execute(
        "CREATE INDEX ix_document_chunks_search_vector_gin "
        "ON public.document_chunks USING gin (search_vector)"
    )
    op.execute(
        "CREATE INDEX ix_document_chunks_metadata_gin "
        "ON public.document_chunks USING gin (metadata)"
    )

    op.execute(
        "REVOKE ALL ON TABLE public.users, public.chat_threads, "
        "public.chat_messages, public.message_citations "
        "FROM PUBLIC, anon, authenticated, service_role"
    )
    op.execute(
        "REVOKE ALL ON TABLE public.source_documents, public.document_chunks "
        "FROM PUBLIC, anon, authenticated, service_role"
    )
    op.execute("GRANT USAGE ON SCHEMA public TO authenticated, service_role")
    op.execute("GRANT SELECT ON TABLE public.users TO authenticated")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.chat_threads, "
        "public.chat_messages, public.message_citations TO authenticated"
    )
    op.execute(
        "GRANT ALL ON TABLE public.users, public.chat_threads, public.chat_messages, "
        "public.message_citations, public.source_documents, public.document_chunks "
        "TO service_role"
    )

    op.execute("ALTER TABLE public.users ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.chat_threads ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.message_citations ENABLE ROW LEVEL SECURITY")

    op.execute(
        "CREATE POLICY users_select_own ON public.users "
        "FOR SELECT TO authenticated "
        "USING (id = (select auth.uid()))"
    )
    op.execute(
        "CREATE POLICY chat_threads_owner_access ON public.chat_threads "
        "FOR ALL TO authenticated "
        "USING (user_id = (select auth.uid())) "
        "WITH CHECK (user_id = (select auth.uid()))"
    )
    op.execute(
        "CREATE POLICY chat_messages_owner_access ON public.chat_messages "
        "FOR ALL TO authenticated "
        "USING (EXISTS ("
        "SELECT 1 FROM public.chat_threads AS thread "
        "WHERE thread.id = chat_messages.thread_id "
        "AND thread.user_id = (select auth.uid()))) "
        "WITH CHECK (EXISTS ("
        "SELECT 1 FROM public.chat_threads AS thread "
        "WHERE thread.id = chat_messages.thread_id "
        "AND thread.user_id = (select auth.uid())))"
    )
    op.execute(
        "CREATE POLICY message_citations_owner_access ON public.message_citations "
        "FOR ALL TO authenticated "
        "USING (EXISTS ("
        "SELECT 1 FROM public.chat_messages AS message "
        "JOIN public.chat_threads AS thread ON thread.id = message.thread_id "
        "WHERE message.id = message_citations.message_id "
        "AND thread.user_id = (select auth.uid()))) "
        "WITH CHECK (EXISTS ("
        "SELECT 1 FROM public.chat_messages AS message "
        "JOIN public.chat_threads AS thread ON thread.id = message.thread_id "
        "WHERE message.id = message_citations.message_id "
        "AND thread.user_id = (select auth.uid())))"
    )


def downgrade() -> None:
    op.drop_table("message_citations", schema="public")
    op.drop_table("chat_messages", schema="public")
    op.drop_table("chat_threads", schema="public")
    op.drop_table("document_chunks", schema="public")
    op.drop_table("source_documents", schema="public")
    op.drop_table("users", schema="public")
