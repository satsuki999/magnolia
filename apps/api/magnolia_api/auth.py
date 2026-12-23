from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, HTTPException, Response
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import get_settings
from .models import AuditEvent, AuthSession, Membership, Organization, User
from .schemas import LoginIn, MeOut, RegisterIn
from .security import (
    COOKIE,
    Db,
    Reader,
    hash_password,
    hash_token,
    new_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _open_session(db: Session, response: Response, user_id: UUID, org_id: UUID) -> None:
    settings = get_settings()
    token = new_token()
    lifetime = timedelta(hours=settings.session_hours)
    now = datetime.now(UTC)
    db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
    db.add(
        AuthSession(
            token_hash=hash_token(token), user_id=user_id, org_id=org_id, expires_at=now + lifetime
        )
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


@router.post("/register", status_code=201)
def register(body: RegisterIn, response: Response, db: Db) -> MeOut:
    if not get_settings().allow_registration:
        raise HTTPException(403, "La création de compte est fermée")
    user = User(email=body.email, password_hash=hash_password(body.password))
    org = Organization(name=body.organization)
    db.add_all([user, org])
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Un compte existe déjà avec cet e-mail") from None
    db.add(Membership(org_id=org.id, user_id=user.id, role="owner"))
    db.flush()
    db.add(AuditEvent(org_id=org.id, user_id=user.id, action="auth.registered", subject=user.email))
    _open_session(db, response, user.id, org.id)
    db.commit()
    return MeOut(user_id=user.id, org_id=org.id, email=user.email, role="owner")


@router.post("/login")
def login(body: LoginIn, response: Response, db: Db) -> MeOut:
    settings = get_settings()
    since = datetime.now(UTC) - timedelta(minutes=settings.login_window_minutes)
    failures = db.scalar(
        select(func.count())
        .select_from(AuditEvent)
        .where(
            AuditEvent.action == "auth.login_failed",
            AuditEvent.subject == body.email,
            AuditEvent.created_at > since,
        )
    )
    if failures >= settings.login_max_failures:
        raise HTTPException(429, "Trop d'essais. Réessayez dans quelques minutes.")

    user = db.scalar(select(User).where(User.email == body.email))
    if not verify_password(user.password_hash if user else None, body.password):
        db.add(AuditEvent(action="auth.login_failed", subject=body.email))
        db.commit()
        raise HTTPException(401, "E-mail ou mot de passe incorrect")

    membership = db.scalar(
        select(Membership).where(Membership.user_id == user.id).order_by(Membership.org_id).limit(1)
    )
    if membership is None:
        raise HTTPException(403, "Ce compte n'appartient à aucune organisation")
    db.add(
        AuditEvent(
            org_id=membership.org_id, user_id=user.id, action="auth.logged_in", subject=user.email
        )
    )
    _open_session(db, response, user.id, membership.org_id)
    db.commit()
    return MeOut(user_id=user.id, org_id=membership.org_id, email=user.email, role=membership.role)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    db: Db,
    magnolia_session: Annotated[str | None, Cookie(alias=COOKIE)] = None,
) -> None:
    if magnolia_session is not None:
        db.execute(
            delete(AuthSession).where(AuthSession.token_hash == hash_token(magnolia_session))
        )
        db.commit()
    response.delete_cookie(COOKIE)


@router.get("/me")
def me(ctx: Reader) -> MeOut:
    return MeOut.model_validate(ctx)
