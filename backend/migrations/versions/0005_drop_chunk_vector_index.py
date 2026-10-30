"""Drop the HNSW index on chunk embeddings (ticket 09).

Retrieval searches one document at a time. A filtered HNSW search can return fewer than k
chunks, and an exact sort over one document's chunks (at most about 160) is fast.

Revision ID: 0005_drop_chunk_vector_index
Revises: 0004_chunks
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_drop_chunk_vector_index"
down_revision: str | None = "0004_chunks"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_chunks_embedding", table_name="chunks")


def downgrade() -> None:
    op.execute(
        "CREATE INDEX ix_chunks_embedding ON chunks USING hnsw (embedding vector_cosine_ops)"
    )
