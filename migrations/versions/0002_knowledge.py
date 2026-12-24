"""knowledge"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("path", sa.String(length=500), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("pole", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("frontmatter", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("tags", postgresql.ARRAY(sa.String(length=64)), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("entity_id", sa.Uuid(), nullable=True),
        sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False),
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
        sa.CheckConstraint("kind in ('note','annex')", name=op.f("ck_documents_kind")),
        sa.ForeignKeyConstraint(
            ["org_id", "case_id", "entity_id"],
            ["entities.org_id", "entities.case_id", "entities.id"],
            name=op.f("fk_documents_org_id_case_id_entity_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id", "case_id", "source_id"],
            ["sources.org_id", "sources.case_id", "sources.id"],
            name=op.f("fk_documents_org_id_case_id_source_id"),
        ),
        sa.ForeignKeyConstraint(
            ["org_id", "case_id"],
            ["cases.org_id", "cases.id"],
            name=op.f("fk_documents_org_id_case_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_documents")),
        sa.UniqueConstraint("org_id", "case_id", "id", name=op.f("uq_documents_org_id_case_id_id")),
        sa.UniqueConstraint(
            "org_id", "case_id", "path", name=op.f("uq_documents_org_id_case_id_path")
        ),
    )
    op.create_index(
        op.f("ix_documents_org_id_case_id_pole"),
        "documents",
        ["org_id", "case_id", "pole"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_documents_org_id_case_id_pole"), table_name="documents")
    op.drop_table("documents")
