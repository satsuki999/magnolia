"""Modèle de données partagé.

Chaque ligne d'un dossier porte (org_id, case_id). Les clés étrangères composites empêchent
PostgreSQL d'accepter une référence vers une autre organisation ou un autre dossier.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {datetime: DateTime(timezone=True)}


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (CheckConstraint("role in ('owner','analyst','viewer')", name="role"),)

    org_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    role: Mapped[str] = mapped_column(String(16))


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["org_id", "user_id"],
            ["memberships.org_id", "memberships.user_id"],
            ondelete="CASCADE",
        ),
    )

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    org_id: Mapped[UUID]
    user_id: Mapped[UUID]
    expires_at: Mapped[datetime] = mapped_column(index=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index(None, "action", "subject", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(64))
    subject: Mapped[str] = mapped_column(String(254))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (UniqueConstraint("org_id", "id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


def _case_fk() -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["org_id", "case_id"], ["cases.org_id", "cases.id"], ondelete="CASCADE"
    )


def _in_case_fk(column: str, table: str, ondelete: str | None) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["org_id", "case_id", column],
        [f"{table}.org_id", f"{table}.case_id", f"{table}.id"],
        ondelete=ondelete,
    )


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (_case_fk(), UniqueConstraint("org_id", "case_id", "id"))

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID]
    case_id: Mapped[UUID]
    title: Mapped[str] = mapped_column(String(300))
    url: Mapped[str | None] = mapped_column(Text)
    acquired_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Document(Base):
    """Note ou annexe importée d'un coffre. Le texte intégral vit ici, pas dans l'entité."""

    __tablename__ = "documents"
    __table_args__ = (
        _case_fk(),
        _in_case_fk("source_id", "sources", None),
        _in_case_fk("entity_id", "entities", "CASCADE"),
        UniqueConstraint("org_id", "case_id", "id"),
        UniqueConstraint("org_id", "case_id", "path"),
        CheckConstraint("kind in ('note','annex')", name="kind"),
        Index(None, "org_id", "case_id", "pole"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID]
    case_id: Mapped[UUID]
    path: Mapped[str] = mapped_column(String(500))
    title: Mapped[str] = mapped_column(String(300))
    pole: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    body: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    frontmatter: Mapped[dict] = mapped_column(JSONB, default=dict)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list)
    source_id: Mapped[UUID | None]
    entity_id: Mapped[UUID | None]
    acquired_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class _Claim:
    """Champs communs aux entités et relations : ce qui est affirmé, et sur quelle base."""

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID]
    case_id: Mapped[UUID]
    type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[int]
    source_id: Mapped[UUID | None]
    notes: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list)
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


def _claim_checks() -> tuple[CheckConstraint, ...]:
    return (
        CheckConstraint("status in ('observed','reported','hypothesis')", name="status"),
        CheckConstraint("confidence between 0 and 100", name="confidence"),
        # Un fait observé ou rapporté sans source n'est pas vérifiable.
        CheckConstraint("status = 'hypothesis' or source_id is not null", name="sourced"),
    )


class Entity(_Claim, Base):
    __tablename__ = "entities"
    __table_args__ = (
        _case_fk(),
        _in_case_fk("source_id", "sources", None),
        UniqueConstraint("org_id", "case_id", "id"),
        *_claim_checks(),
    )

    label: Mapped[str] = mapped_column(String(300))
    properties: Mapped[dict] = mapped_column(JSONB, default=dict)
    x: Mapped[float]
    y: Mapped[float]


class Relation(_Claim, Base):
    __tablename__ = "relations"
    __table_args__ = (
        _case_fk(),
        _in_case_fk("source_id", "sources", None),
        _in_case_fk("from_id", "entities", "CASCADE"),
        _in_case_fk("to_id", "entities", "CASCADE"),
        Index(None, "org_id", "case_id", "from_id"),
        Index(None, "org_id", "case_id", "to_id"),
        *_claim_checks(),
    )

    from_id: Mapped[UUID]
    to_id: Mapped[UUID]
