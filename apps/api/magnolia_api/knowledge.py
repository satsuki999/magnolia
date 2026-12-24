"""Import d'un coffre Obsidian vers un dossier Magnolia.

Le chemin du coffre vient uniquement de la configuration serveur. L'API n'accepte
aucun chemin fourni par le client.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import AuditEvent, Case, Document, Entity, Relation, Source

TEXT_SUFFIXES = {".md", ".txt", ".csv", ".json", ".py", ".html", ".out", ".base", ".canvas"}
SKIP_DIRS = {".obsidian", ".git", "__pycache__", "node_modules"}
MAX_BYTES = 1_000_000
SOURCE_TITLE = "Coffre Obsidian — 2027 Tel Aviv"
CASE_TITLE = "2027 Tel Aviv — Second Brain"
WIKI_LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
HEADING = re.compile(r"^#\s+(.+)$", re.MULTILINE)

POLES = {
    "00-MOC": ("moc", "Cartes thématiques"),
    "01-quanty": ("quanty", "Quanty"),
    "02-final-boss": ("final_boss", "FINAL BOSS"),
    "03-fiscalisto": ("fiscalisto", "Fiscalisto / Banquisto"),
    "04-analyst-cat": ("analyst_cat", "Analyst Cat"),
    "05-coach-meimei": ("coach_meimei", "coach meimei"),
}
HOME = ("home", "Second brain")


@dataclass
class ParsedFile:
    path: str
    title: str
    pole: str
    kind: str
    body: str
    sha256: str
    frontmatter: dict
    tags: list[str]
    links: list[str]


@dataclass
class VaultScan:
    files: list[ParsedFile] = field(default_factory=list)
    skipped: int = 0


def vault_root() -> Path | None:
    raw = get_settings().vault_path
    if not raw.strip():
        return None
    path = Path(raw).expanduser()
    if not path.is_dir():
        return None
    nested = path / "obsidian-vault"
    if nested.is_dir() and (
        (nested / "00-BRAIN-HOME.md").is_file() or not (path / "00-BRAIN-HOME.md").is_file()
    ):
        path = nested
    return path.resolve()


def vault_status() -> dict:
    root = vault_root()
    if not get_settings().vault_path:
        return {"configured": False, "available": False, "files": 0}
    if root is None:
        return {"configured": True, "available": False, "files": 0}
    return {"configured": True, "available": True, "files": len(scan_vault(root).files)}


def scan_vault(root: Path) -> VaultScan:
    root = root.resolve()
    scan = VaultScan()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(
            name for name in dirnames if name not in SKIP_DIRS and not name.startswith(".")
        )
        for name in sorted(filenames):
            path = Path(dirpath) / name
            parsed = _read_file(root, path)
            if parsed is None:
                scan.skipped += 1
                continue
            scan.files.append(parsed)
    return scan


def parse_markdown(path: str, text: str) -> ParsedFile:
    frontmatter, body = split_frontmatter(text)
    title = _title(path, body, frontmatter)
    tags = _tags(frontmatter)
    return ParsedFile(
        path=path,
        title=title,
        pole=_pole(path),
        kind="note" if path.lower().endswith(".md") else "annex",
        body=text,
        sha256=hashlib.sha256(text.encode()).hexdigest(),
        frontmatter=frontmatter,
        tags=tags,
        links=extract_links(body if path.lower().endswith(".md") else ""),
    )


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    raw = text[3:end].strip("\n")
    rest = text[end + 4 :].lstrip("\n")
    data: dict = {}
    current: str | None = None
    for line in raw.splitlines():
        if line.startswith("  - ") and current:
            data.setdefault(current, [])
            if isinstance(data[current], list):
                data[current].append(line[4:].strip().strip("'\""))
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        current = key
        if value == "":
            data[key] = []
        elif value.startswith("[") and value.endswith("]"):
            data[key] = [
                item.strip().strip("'\"") for item in value[1:-1].split(",") if item.strip()
            ]
        else:
            data[key] = value.strip("'\"")
    return data, rest


def extract_links(text: str) -> list[str]:
    seen: list[str] = []
    for match in WIKI_LINK.finditer(text):
        target = match.group(1).strip().replace("\\", "/")
        if target and target not in seen:
            seen.append(target)
    return seen


def resolve_link(target: str, by_path: dict[str, str], by_stem: dict[str, list[str]]) -> str | None:
    cleaned = target.strip().lstrip("./").replace("\\", "/")
    candidates = [cleaned, f"{cleaned}.md"]
    lower = {path.lower(): path for path in by_path}
    for candidate in candidates:
        if candidate in by_path:
            return candidate
        found = lower.get(candidate.lower())
        if found:
            return found
    stem = Path(cleaned).name
    if stem.lower().endswith(".md"):
        stem = stem[:-3]
    matches = by_stem.get(stem.lower(), [])
    return matches[0] if len(matches) == 1 else None


def import_vault(db: Session, org_id: UUID, case_id: UUID, user_id: UUID, root: Path) -> dict:
    scan = scan_vault(root)
    now = datetime.now(UTC)
    source = _source(db, org_id, case_id, now)
    poles = _poles(db, org_id, case_id, source.id)
    existing = {
        doc.path: doc
        for doc in db.scalars(
            select(Document).where(Document.org_id == org_id, Document.case_id == case_id)
        )
    }
    created = updated = unchanged = 0
    by_path: dict[str, Document] = {}
    for index, parsed in enumerate(scan.files):
        document = existing.get(parsed.path)
        if document is None:
            entity = _new_entity(db, org_id, case_id, source.id, parsed, poles, index)
            document = Document(
                org_id=org_id,
                case_id=case_id,
                path=parsed.path,
                title=parsed.title,
                pole=parsed.pole,
                kind=parsed.kind,
                body=parsed.body,
                sha256=parsed.sha256,
                frontmatter=parsed.frontmatter,
                tags=parsed.tags,
                source_id=source.id,
                entity_id=entity.id,
                acquired_at=now,
            )
            db.add(document)
            db.flush()
            entity.properties = {**entity.properties, "document_id": str(document.id)}
            created += 1
        elif document.sha256 != parsed.sha256 or document.title != parsed.title:
            document.title = parsed.title
            document.pole = parsed.pole
            document.kind = parsed.kind
            document.body = parsed.body
            document.sha256 = parsed.sha256
            document.frontmatter = parsed.frontmatter
            document.tags = parsed.tags
            document.acquired_at = now
            document.updated_at = now
            _refresh_entity(db, org_id, case_id, document, parsed, source.id)
            updated += 1
        else:
            unchanged += 1
        by_path[parsed.path] = document

    relations, unresolved = _link(db, org_id, case_id, source.id, scan.files, by_path, poles)
    db.add(
        AuditEvent(
            org_id=org_id, user_id=user_id, action="knowledge.imported", subject=str(case_id)
        )
    )
    db.commit()
    entity_count = db.scalar(
        select(func.count())
        .select_from(Entity)
        .where(Entity.org_id == org_id, Entity.case_id == case_id)
    )
    return {
        "documents": len(scan.files),
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
        "entities": entity_count or 0,
        "relations": relations,
        "unresolved_links": unresolved,
        "skipped": scan.skipped,
    }


def knowledge_summary(db: Session, org_id: UUID, case_id: UUID) -> dict:
    rows = db.execute(
        select(Document.pole, Document.kind, func.count())
        .where(Document.org_id == org_id, Document.case_id == case_id)
        .group_by(Document.pole, Document.kind)
    ).all()
    poles: dict[str, int] = {}
    notes = annexes = 0
    for pole, kind, count in rows:
        poles[pole] = poles.get(pole, 0) + count
        if kind == "note":
            notes += count
        else:
            annexes += count
    return {"documents": notes + annexes, "notes": notes, "annexes": annexes, "poles": poles}


def list_documents(
    db: Session,
    org_id: UUID,
    case_id: UUID,
    *,
    query: str = "",
    pole: str = "",
    kind: str = "",
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    filters = [Document.org_id == org_id, Document.case_id == case_id]
    if pole:
        filters.append(Document.pole == pole)
    if kind:
        filters.append(Document.kind == kind)
    if query:
        pattern = f"%{_escape_like(query)}%"
        filters.append(
            or_(
                Document.title.ilike(pattern, escape="\\"),
                Document.path.ilike(pattern, escape="\\"),
                Document.body.ilike(pattern, escape="\\"),
            )
        )
    total = db.scalar(select(func.count()).select_from(Document).where(*filters)) or 0
    rows = db.scalars(
        select(Document)
        .where(*filters)
        .order_by(Document.pole, Document.path)
        .limit(limit)
        .offset(offset)
    ).all()
    return [_preview(row, query) for row in rows], total


def resolve_document(db: Session, org_id: UUID, case_id: UUID, target: str) -> dict | None:
    rows = db.scalars(
        select(Document).where(Document.org_id == org_id, Document.case_id == case_id)
    ).all()
    by_path = {row.path: row.path for row in rows}
    by_stem: dict[str, list[str]] = {}
    for row in rows:
        by_stem.setdefault(Path(row.path).stem.lower(), []).append(row.path)
        by_stem.setdefault(Path(row.path).name.lower(), []).append(row.path)
    resolved = resolve_link(target, by_path, by_stem)
    if resolved is None:
        return None
    document = next(row for row in rows if row.path == resolved)
    return _preview(document, "")


def get_document(db: Session, org_id: UUID, case_id: UUID, document_id: UUID) -> dict | None:
    document = db.scalar(
        select(Document).where(
            Document.org_id == org_id, Document.case_id == case_id, Document.id == document_id
        )
    )
    if document is None:
        return None
    outgoing, incoming = _neighbors(db, org_id, case_id, document)
    payload = _preview(document, "")
    payload.update(
        {
            "body": document.body,
            "sha256": document.sha256,
            "frontmatter": document.frontmatter,
            "source_id": document.source_id,
            "acquired_at": document.acquired_at,
            "outgoing": outgoing,
            "incoming": incoming,
        }
    )
    return payload


def ensure_brain_case(db: Session, org_id: UUID, user_id: UUID) -> Case:
    case = db.scalar(
        select(Case)
        .where(Case.org_id == org_id, Case.title == CASE_TITLE)
        .order_by(Case.created_at)
    )
    if case:
        return case
    case = Case(
        org_id=org_id,
        created_by=user_id,
        title=CASE_TITLE,
        description="Connaissances importées du coffre Obsidian 2027 Tel Aviv.",
    )
    db.add(case)
    db.flush()
    db.add(AuditEvent(org_id=org_id, user_id=user_id, action="cases.created", subject=str(case.id)))
    db.commit()
    db.refresh(case)
    return case


def _read_file(root: Path, path: Path) -> ParsedFile | None:
    if path.is_symlink() or path.suffix.lower() not in TEXT_SUFFIXES:
        return None
    try:
        resolved = path.resolve()
        if not resolved.is_relative_to(root) or not resolved.is_file():
            return None
        if resolved.stat().st_size > MAX_BYTES:
            return None
        text = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    relative = resolved.relative_to(root).as_posix()
    return parse_markdown(relative, text)


def _title(path: str, body: str, frontmatter: dict) -> str:
    heading = HEADING.search(body)
    if heading:
        title = heading.group(1).strip()
        if title and title.lower() not in {"(post)", "post", "untitled", "sans titre"}:
            return title[:300]
    if isinstance(frontmatter.get("title"), str) and frontmatter["title"]:
        return str(frontmatter["title"])[:300]
    if isinstance(frontmatter.get("category"), str) and frontmatter["category"]:
        return f"{Path(path).stem} — {frontmatter['category']}"[:300]
    return Path(path).stem[:300]


def _tags(frontmatter: dict) -> list[str]:
    raw = frontmatter.get("tags", [])
    values = raw if isinstance(raw, list) else [raw]
    tags: list[str] = []
    for item in values:
        tag = str(item).strip()[:64]
        if tag and tag not in tags:
            tags.append(tag)
        if len(tags) == 50:
            break
    return tags


def _pole(path: str) -> str:
    top = path.split("/", 1)[0]
    if top in POLES:
        return POLES[top][0]
    return HOME[0]


def _source(db: Session, org_id: UUID, case_id: UUID, now: datetime) -> Source:
    source = db.scalar(
        select(Source).where(
            Source.org_id == org_id, Source.case_id == case_id, Source.title == SOURCE_TITLE
        )
    )
    if source:
        return source
    source = Source(org_id=org_id, case_id=case_id, title=SOURCE_TITLE, acquired_at=now)
    db.add(source)
    db.flush()
    return source


def _poles(db: Session, org_id: UUID, case_id: UUID, source_id: UUID) -> dict[str, Entity]:
    existing = {
        entity.properties.get("pole"): entity
        for entity in db.scalars(
            select(Entity).where(
                Entity.org_id == org_id, Entity.case_id == case_id, Entity.type == "pole"
            )
        )
        if entity.properties.get("pole")
    }
    labels = {HOME[0]: HOME[1], **{key: label for key, label in POLES.values()}}
    poles: dict[str, Entity] = {}
    ordered = [HOME[0], *[item[0] for item in POLES.values()]]
    for index, pole in enumerate(ordered):
        entity = existing.get(pole)
        if entity is None:
            angle = (2 * math.pi * index) / len(ordered)
            entity = Entity(
                org_id=org_id,
                case_id=case_id,
                type="pole",
                label=labels[pole],
                status="reported",
                confidence=90,
                source_id=source_id,
                notes="",
                tags=[pole],
                properties={"pole": pole},
                x=140 * math.cos(angle),
                y=140 * math.sin(angle),
            )
            db.add(entity)
            db.flush()
        poles[pole] = entity
    return poles


def _new_entity(
    db: Session,
    org_id: UUID,
    case_id: UUID,
    source_id: UUID,
    parsed: ParsedFile,
    poles: dict[str, Entity],
    index: int,
) -> Entity:
    hub = poles[parsed.pole]
    angle = index * 2.399963
    radius = 28 + 8 * math.sqrt(index % 40)
    entity = Entity(
        org_id=org_id,
        case_id=case_id,
        type=parsed.kind,
        label=parsed.title[:300],
        status="reported",
        confidence=80,
        source_id=source_id,
        notes=_excerpt(parsed.body),
        tags=parsed.tags[:50],
        properties={"path": parsed.path, "pole": parsed.pole, "kind": parsed.kind},
        x=hub.x + radius * math.cos(angle),
        y=hub.y + radius * math.sin(angle),
    )
    db.add(entity)
    db.flush()
    return entity


def _refresh_entity(
    db: Session,
    org_id: UUID,
    case_id: UUID,
    document: Document,
    parsed: ParsedFile,
    source_id: UUID,
) -> None:
    if document.entity_id is None:
        return
    entity = db.scalar(
        select(Entity).where(
            Entity.org_id == org_id, Entity.case_id == case_id, Entity.id == document.entity_id
        )
    )
    if entity is None:
        return
    entity.label = parsed.title[:300]
    entity.notes = _excerpt(parsed.body)
    entity.tags = parsed.tags[:50]
    entity.source_id = source_id
    entity.properties = {
        **entity.properties,
        "path": parsed.path,
        "pole": parsed.pole,
        "kind": parsed.kind,
        "document_id": str(document.id),
    }
    entity.version += 1


def _link(
    db: Session,
    org_id: UUID,
    case_id: UUID,
    source_id: UUID,
    files: list[ParsedFile],
    documents: dict[str, Document],
    poles: dict[str, Entity],
) -> tuple[int, int]:
    by_path = {path: path for path in documents}
    by_stem: dict[str, list[str]] = {}
    for path in documents:
        by_stem.setdefault(Path(path).stem.lower(), []).append(path)
        by_stem.setdefault(Path(path).name.lower(), []).append(path)

    existing = {
        (relation.from_id, relation.to_id, relation.type)
        for relation in db.scalars(
            select(Relation).where(Relation.org_id == org_id, Relation.case_id == case_id)
        )
    }
    created = 0
    unresolved = 0

    def add(from_id: UUID | None, to_id: UUID | None, rel_type: str) -> None:
        nonlocal created
        if from_id is None or to_id is None or from_id == to_id:
            return
        key = (from_id, to_id, rel_type)
        if key in existing:
            return
        db.add(
            Relation(
                org_id=org_id,
                case_id=case_id,
                type=rel_type,
                status="reported",
                confidence=80,
                source_id=source_id,
                notes="",
                tags=[],
                from_id=from_id,
                to_id=to_id,
            )
        )
        existing.add(key)
        created += 1

    for parsed in files:
        document = documents[parsed.path]
        add(document.entity_id, poles[parsed.pole].id, "appartient_a")
        for target in parsed.links:
            resolved = resolve_link(target, by_path, by_stem)
            if resolved is None:
                unresolved += 1
                continue
            add(document.entity_id, documents[resolved].entity_id, "wiki_link")
    db.flush()
    total = db.scalar(
        select(func.count()).select_from(Relation).where(
            Relation.org_id == org_id, Relation.case_id == case_id
        )
    )
    return total or 0, unresolved


def _neighbors(
    db: Session, org_id: UUID, case_id: UUID, document: Document
) -> tuple[list[UUID], list[UUID]]:
    if document.entity_id is None:
        return [], []
    relations = db.scalars(
        select(Relation).where(
            Relation.org_id == org_id,
            Relation.case_id == case_id,
            Relation.type == "wiki_link",
            or_(Relation.from_id == document.entity_id, Relation.to_id == document.entity_id),
        )
    ).all()
    entity_ids = {relation.from_id for relation in relations} | {
        relation.to_id for relation in relations
    }
    docs = {
        row.entity_id: row.id
        for row in db.scalars(
            select(Document).where(
                Document.org_id == org_id,
                Document.case_id == case_id,
                Document.entity_id.in_(entity_ids),
            )
        )
        if row.entity_id
    }
    outgoing = [
        docs[relation.to_id]
        for relation in relations
        if relation.from_id == document.entity_id and relation.to_id in docs
    ]
    incoming = [
        docs[relation.from_id]
        for relation in relations
        if relation.to_id == document.entity_id and relation.from_id in docs
    ]
    return outgoing, incoming


def _preview(document: Document, query: str) -> dict:
    text = document.body
    if query:
        index = text.lower().find(query.lower())
        start = max(0, index - 80) if index >= 0 else 0
        snippet = text[start : start + 240]
    else:
        snippet = text[:240]
    return {
        "id": document.id,
        "path": document.path,
        "title": document.title,
        "pole": document.pole,
        "kind": document.kind,
        "tags": document.tags,
        "entity_id": document.entity_id,
        "preview": snippet.replace("\n", " ").strip(),
        "updated_at": document.updated_at,
    }


def _excerpt(body: str) -> str:
    _, text = split_frontmatter(body)
    return text.strip()[:2000]


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
