from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import AuditEvent, Case, Entity, Relation, Source
from .schemas import (
    CaseIn,
    CaseOut,
    CasePage,
    ClaimPatch,
    EntityIn,
    EntityOut,
    EntityPatch,
    GraphOut,
    RelationIn,
    RelationOut,
    RelationPatch,
    SourceIn,
    SourceOut,
)
from .security import Context, Db, Owner, Reader, Writer

router = APIRouter(prefix="/cases", tags=["cases"])


def _audit(db: Session, ctx: Context, action: str, subject: UUID) -> None:
    db.add(AuditEvent(org_id=ctx.org_id, user_id=ctx.user_id, action=action, subject=str(subject)))


def _case(db: Session, ctx: Context, case_id: UUID) -> Case:
    case = db.scalar(select(Case).where(Case.org_id == ctx.org_id, Case.id == case_id))
    if case is None:
        raise HTTPException(404, "Dossier introuvable")
    return case


def _locked[T: (Entity, Relation)](
    db: Session, ctx: Context, model: type[T], case_id: UUID, item_id: UUID
) -> T:
    item = db.scalar(
        select(model)
        .where(model.org_id == ctx.org_id, model.case_id == case_id, model.id == item_id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(404, "Élément introuvable")
    return item


def _create[T: (Source, Entity, Relation)](
    db: Session, ctx: Context, model: type[T], case_id: UUID, values: dict
) -> T:
    _case(db, ctx, case_id)
    item = model(org_id=ctx.org_id, case_id=case_id, **values)
    db.add(item)
    db.flush()
    _audit(db, ctx, f"{model.__tablename__}.created", item.id)
    db.commit()
    return item


def _update[T: (Entity, Relation)](
    db: Session, ctx: Context, model: type[T], case_id: UUID, item_id: UUID, body: ClaimPatch
) -> T:
    item = _locked(db, ctx, model, case_id, item_id)
    if item.version != body.version:
        raise HTTPException(409, "Modifié entre-temps : rechargez avant d'enregistrer")
    for name, value in body.model_dump(exclude_unset=True, exclude={"version"}).items():
        setattr(item, name, value)
    item.version += 1
    _audit(db, ctx, f"{model.__tablename__}.updated", item.id)
    db.commit()
    db.refresh(item)
    return item


def _delete(
    db: Session, ctx: Context, model: type[Entity] | type[Relation], case_id: UUID, item_id: UUID
) -> None:
    db.delete(_locked(db, ctx, model, case_id, item_id))
    _audit(db, ctx, f"{model.__tablename__}.deleted", item_id)
    db.commit()


@router.get("")
def list_cases(
    ctx: Reader,
    db: Db,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CasePage:
    mine = Case.org_id == ctx.org_id
    items = db.scalars(
        select(Case)
        .where(mine)
        .order_by(Case.created_at.desc(), Case.id)
        .limit(limit)
        .offset(offset)
    )
    return CasePage(
        items=[CaseOut.model_validate(case) for case in items],
        total=db.scalar(select(func.count()).select_from(Case).where(mine)),
    )


@router.post("", status_code=201, response_model=CaseOut)
def create_case(body: CaseIn, ctx: Writer, db: Db):
    case = Case(org_id=ctx.org_id, created_by=ctx.user_id, **body.model_dump())
    db.add(case)
    db.flush()
    _audit(db, ctx, "cases.created", case.id)
    db.commit()
    return case


@router.get("/{case_id}", response_model=CaseOut)
def get_case(case_id: UUID, ctx: Reader, db: Db):
    return _case(db, ctx, case_id)


@router.delete("/{case_id}", status_code=204)
def delete_case(case_id: UUID, ctx: Owner, db: Db) -> None:
    db.delete(_case(db, ctx, case_id))
    _audit(db, ctx, "cases.deleted", case_id)
    db.commit()


@router.get("/{case_id}/graph", response_model=GraphOut)
def get_graph(case_id: UUID, ctx: Reader, db: Db):
    _case(db, ctx, case_id)

    def rows(model):
        return db.scalars(
            select(model)
            .where(model.org_id == ctx.org_id, model.case_id == case_id)
            .order_by(model.created_at, model.id)
        ).all()

    return {"entities": rows(Entity), "relations": rows(Relation), "sources": rows(Source)}


@router.post("/{case_id}/sources", status_code=201, response_model=SourceOut)
def create_source(case_id: UUID, body: SourceIn, ctx: Writer, db: Db):
    values = body.model_dump()
    values["url"] = str(body.url) if body.url else None
    return _create(db, ctx, Source, case_id, values)


@router.post("/{case_id}/entities", status_code=201, response_model=EntityOut)
def create_entity(case_id: UUID, body: EntityIn, ctx: Writer, db: Db):
    return _create(db, ctx, Entity, case_id, body.model_dump())


@router.patch("/{case_id}/entities/{entity_id}", response_model=EntityOut)
def update_entity(case_id: UUID, entity_id: UUID, body: EntityPatch, ctx: Writer, db: Db):
    return _update(db, ctx, Entity, case_id, entity_id, body)


@router.delete("/{case_id}/entities/{entity_id}", status_code=204)
def delete_entity(case_id: UUID, entity_id: UUID, ctx: Writer, db: Db) -> None:
    _delete(db, ctx, Entity, case_id, entity_id)


@router.post("/{case_id}/relations", status_code=201, response_model=RelationOut)
def create_relation(case_id: UUID, body: RelationIn, ctx: Writer, db: Db):
    return _create(db, ctx, Relation, case_id, body.model_dump())


@router.patch("/{case_id}/relations/{relation_id}", response_model=RelationOut)
def update_relation(case_id: UUID, relation_id: UUID, body: RelationPatch, ctx: Writer, db: Db):
    return _update(db, ctx, Relation, case_id, relation_id, body)


@router.delete("/{case_id}/relations/{relation_id}", status_code=204)
def delete_relation(case_id: UUID, relation_id: UUID, ctx: Writer, db: Db) -> None:
    _delete(db, ctx, Relation, case_id, relation_id)
