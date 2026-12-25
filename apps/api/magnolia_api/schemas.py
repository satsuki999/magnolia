from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    field_validator,
)

Status = Literal["observed", "reported", "hypothesis"]
Confidence = Annotated[int, Field(ge=0, le=100)]
TypeName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Tags = Annotated[list[Tag], Field(max_length=50)]
Notes = Annotated[str, StringConstraints(max_length=20_000)]
Coordinate = Annotated[float, Field(allow_inf_nan=False)]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterIn(In):
    email: Email
    password: Annotated[str, StringConstraints(min_length=12, max_length=256)]
    organization: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]


class LoginIn(In):
    email: Email
    password: Annotated[str, StringConstraints(max_length=256)]


class MeOut(Out):
    user_id: UUID
    org_id: UUID
    email: str
    role: str


class CaseIn(In):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    description: Notes = ""


class CaseOut(Out):
    id: UUID
    title: str
    description: str
    created_at: datetime


class CasePage(BaseModel):
    items: list[CaseOut]
    total: int


class SourceIn(In):
    title: Label
    url: HttpUrl | None = None
    acquired_at: AwareDatetime


class SourceOut(Out):
    id: UUID
    title: str
    url: str | None
    acquired_at: datetime


class ClaimIn(In):
    type: TypeName
    status: Status = "hypothesis"
    confidence: Confidence = 50
    source_id: UUID | None = None
    notes: Notes = ""
    tags: Tags = []


class EntityIn(ClaimIn):
    label: Label
    properties: dict[str, str] = {}
    x: Coordinate = 0
    y: Coordinate = 0


class RelationIn(ClaimIn):
    from_id: UUID
    to_id: UUID


class ClaimPatch(In):
    """Seuls les champs envoyés changent. `source_id` est le seul qui accepte null."""

    version: int
    type: TypeName | None = None
    status: Status | None = None
    confidence: Confidence | None = None
    source_id: UUID | None = None
    notes: Notes | None = None
    tags: Tags | None = None

    @field_validator("*")
    @classmethod
    def _no_null(cls, value, info):
        if value is None and info.field_name != "source_id":
            raise ValueError("null is not accepted")
        return value


class EntityPatch(ClaimPatch):
    label: Label | None = None
    properties: dict[str, str] | None = None
    x: Coordinate | None = None
    y: Coordinate | None = None


class RelationPatch(ClaimPatch):
    pass


class ClaimOut(Out):
    id: UUID
    type: str
    status: Status
    confidence: int
    source_id: UUID | None
    notes: str
    tags: list[str]
    version: int
    created_at: datetime
    updated_at: datetime


class EntityOut(ClaimOut):
    label: str
    properties: dict[str, str]
    x: float
    y: float


class RelationOut(ClaimOut):
    from_id: UUID
    to_id: UUID


class GraphOut(BaseModel):
    entities: list[EntityOut]
    relations: list[RelationOut]
    sources: list[SourceOut]


class VaultStatus(BaseModel):
    configured: bool
    available: bool
    files: int


class KnowledgeImportOut(BaseModel):
    documents: int
    created: int
    updated: int
    unchanged: int
    entities: int
    relations: int
    unresolved_links: int
    skipped: int


class KnowledgeSummary(BaseModel):
    documents: int
    notes: int
    annexes: int
    poles: dict[str, int]


class DocumentPreview(Out):
    id: UUID
    path: str
    title: str
    pole: str
    kind: str
    tags: list[str]
    entity_id: UUID | None
    preview: str
    updated_at: datetime


class DocumentPage(BaseModel):
    items: list[DocumentPreview]
    total: int


class DocumentOut(DocumentPreview):
    body: str
    sha256: str
    frontmatter: dict
    source_id: UUID | None
    acquired_at: datetime
    outgoing: list[UUID]
    incoming: list[UUID]
