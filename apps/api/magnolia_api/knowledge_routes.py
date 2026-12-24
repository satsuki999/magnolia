from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from .knowledge import (
    ensure_brain_case,
    get_document,
    import_vault,
    knowledge_summary,
    list_documents,
    resolve_document,
    vault_root,
    vault_status,
)
from .models import Case
from .schemas import (
    CaseOut,
    DocumentOut,
    DocumentPage,
    DocumentPreview,
    KnowledgeImportOut,
    KnowledgeSummary,
    VaultStatus,
)
from .security import Db, Reader, Writer

router = APIRouter(tags=["knowledge"])


def _case(db, ctx, case_id: UUID) -> Case:
    from sqlalchemy import select

    case = db.scalar(select(Case).where(Case.org_id == ctx.org_id, Case.id == case_id))
    if case is None:
        raise HTTPException(404, "Dossier introuvable")
    return case


def _root():
    root = vault_root()
    if get_vault_configured() and root is None:
        raise HTTPException(503, "Coffre configuré mais introuvable sur le disque")
    if root is None:
        raise HTTPException(503, "Coffre Obsidian non configuré (MAGNOLIA_VAULT_PATH)")
    return root


def get_vault_configured() -> bool:
    from .config import get_settings

    return bool(get_settings().vault_path and get_settings().vault_path.strip())


@router.get("/knowledge/vault", response_model=VaultStatus)
def get_vault_status(ctx: Reader):
    return vault_status()


@router.post("/knowledge/bootstrap", response_model=CaseOut)
def bootstrap_brain(ctx: Writer, db: Db):
    _root()
    case = ensure_brain_case(db, ctx.org_id, ctx.user_id)
    import_vault(db, ctx.org_id, case.id, ctx.user_id, _root())
    return case


@router.post("/cases/{case_id}/knowledge/import", response_model=KnowledgeImportOut)
def import_case_knowledge(case_id: UUID, ctx: Writer, db: Db):
    _case(db, ctx, case_id)
    return import_vault(db, ctx.org_id, case_id, ctx.user_id, _root())


@router.get("/cases/{case_id}/knowledge", response_model=KnowledgeSummary)
def get_knowledge(case_id: UUID, ctx: Reader, db: Db):
    _case(db, ctx, case_id)
    return knowledge_summary(db, ctx.org_id, case_id)


@router.get("/cases/{case_id}/knowledge/documents", response_model=DocumentPage)
def search_documents(
    case_id: UUID,
    ctx: Reader,
    db: Db,
    q: Annotated[str, Query(max_length=200)] = "",
    pole: Annotated[str, Query(max_length=64)] = "",
    kind: Annotated[str, Query(max_length=16)] = "",
    limit: Annotated[int, Query(ge=1, le=250)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    _case(db, ctx, case_id)
    items, total = list_documents(
        db, ctx.org_id, case_id, query=q.strip(), pole=pole, kind=kind, limit=limit, offset=offset
    )
    return {"items": items, "total": total}


@router.get("/cases/{case_id}/knowledge/resolve", response_model=DocumentPreview)
def resolve_case_document(
    case_id: UUID,
    ctx: Reader,
    db: Db,
    target: Annotated[str, Query(min_length=1, max_length=300)],
):
    _case(db, ctx, case_id)
    document = resolve_document(db, ctx.org_id, case_id, target)
    if document is None:
        raise HTTPException(404, "Note introuvable")
    return document


@router.get("/cases/{case_id}/knowledge/documents/{document_id}", response_model=DocumentOut)
def read_document(case_id: UUID, document_id: UUID, ctx: Reader, db: Db):
    _case(db, ctx, case_id)
    document = get_document(db, ctx.org_id, case_id, document_id)
    if document is None:
        raise HTTPException(404, "Note introuvable")
    return document
