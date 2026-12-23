"""Add active document-version state for atomic knowledge replacement."""

import sqlalchemy as sa
from alembic import op

revision = "0002_knowledge_document_versions"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "knowledge_documents",
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
    )
    op.create_index(
        "ix_knowledge_documents_active_source",
        "knowledge_documents",
        ["source_name"],
        postgresql_where=sa.text("is_active"),
    )


def downgrade() -> None:
    op.drop_index("ix_knowledge_documents_active_source", table_name="knowledge_documents")
    op.drop_column("knowledge_documents", "is_active")
