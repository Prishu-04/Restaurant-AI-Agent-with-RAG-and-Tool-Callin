"""Add revocable staff sessions, scoped workspace state, and staff audit actors."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003_staff_workspace_security"
down_revision = "0002_knowledge_document_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "staff_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("username", sa.String(120), nullable=False),
        sa.Column("display_name", sa.String(160), nullable=False),
        sa.Column("password_hash", sa.String(300), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("username", name="uq_staff_users_username"),
        sa.CheckConstraint(
            "role IN ('staff_viewer', 'staff_operator')", name="ck_staff_users_role"
        ),
    )
    op.create_table(
        "staff_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("csrf_hash", sa.String(64), nullable=False),
        sa.Column(
            "staff_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("staff_users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_staff_sessions_user_expires", "staff_sessions", ["staff_id", "expires_at"])
    op.add_column(
        "audit_events", sa.Column("actor_staff_id", postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.create_foreign_key(
        "fk_audit_events_staff_actor",
        "audit_events",
        "staff_users",
        ["actor_staff_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "handoff_tickets",
        sa.Column("assigned_staff_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_handoff_tickets_assigned_staff",
        "handoff_tickets",
        "staff_users",
        ["assigned_staff_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "handoff_tickets", sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index(
        "ix_handoff_tickets_status_created", "handoff_tickets", ["status", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_handoff_tickets_status_created", table_name="handoff_tickets")
    op.drop_column("handoff_tickets", "resolved_at")
    op.drop_constraint("fk_handoff_tickets_assigned_staff", "handoff_tickets", type_="foreignkey")
    op.drop_column("handoff_tickets", "assigned_staff_id")
    op.drop_constraint("fk_audit_events_staff_actor", "audit_events", type_="foreignkey")
    op.drop_column("audit_events", "actor_staff_id")
    op.drop_index("ix_staff_sessions_user_expires", table_name="staff_sessions")
    op.drop_table("staff_sessions")
    op.drop_table("staff_users")
