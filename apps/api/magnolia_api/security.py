import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .models import AuthSession, Membership, User

COOKIE = "magnolia_session"

_hasher = PasswordHasher()
# Vérifié quand le compte n'existe pas, pour que la durée de réponse ne le révèle pas.
_DUMMY_HASH = _hasher.hash(secrets.token_hex(16))

Db = Annotated[Session, Depends(get_db)]


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
    except VerifyMismatchError:
        return False
    return password_hash is not None


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def require_csrf_header(x_magnolia_client: Annotated[str | None, Header()] = None) -> None:
    """Un site tiers ne peut envoyer cet en-tête sans préflight CORS, que l'API n'accorde pas."""
    if x_magnolia_client != "web":
        raise HTTPException(403, "En-tête X-Magnolia-Client manquant")


@dataclass(frozen=True, slots=True)
class Context:
    user_id: UUID
    org_id: UUID
    email: str
    role: str


def get_context(
    db: Db, magnolia_session: Annotated[str | None, Cookie(alias=COOKIE)] = None
) -> Context:
    if magnolia_session is None:
        raise HTTPException(401, "Connexion requise")
    row = db.execute(
        select(User.id, AuthSession.org_id, User.email, Membership.role)
        .join(User, User.id == AuthSession.user_id)
        .join(
            Membership,
            (Membership.user_id == AuthSession.user_id) & (Membership.org_id == AuthSession.org_id),
        )
        .where(
            AuthSession.token_hash == hash_token(magnolia_session),
            AuthSession.expires_at > datetime.now(UTC),
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(401, "Session expirée")
    return Context(*row)


Reader = Annotated[Context, Depends(get_context)]


def _writer(ctx: Reader) -> Context:
    if ctx.role == "viewer":
        raise HTTPException(403, "Accès en lecture seule")
    return ctx


def _owner(ctx: Reader) -> Context:
    if ctx.role != "owner":
        raise HTTPException(403, "Réservé au propriétaire de l'organisation")
    return ctx


Writer = Annotated[Context, Depends(_writer)]
Owner = Annotated[Context, Depends(_owner)]
