from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from . import auth, cases, knowledge_routes
from .security import Db, require_csrf_header

app = FastAPI(title="MAGNOLIA API", version="0.2.0")

guarded = [Depends(require_csrf_header)]
app.include_router(auth.router, prefix="/api", dependencies=guarded)
app.include_router(cases.router, prefix="/api", dependencies=guarded)
app.include_router(knowledge_routes.router, prefix="/api", dependencies=guarded)


@app.exception_handler(IntegrityError)
def integrity_error(_: Request, __: IntegrityError) -> JSONResponse:
    """Référence hors du dossier, ou fait observé/rapporté sans source : refusé par PostgreSQL."""
    return JSONResponse(
        {"detail": "Reference missing from this case, or source missing for this status"}, 422
    )


@app.get("/api/health")
def health(db: Db) -> dict[str, str]:
    db.execute(text("select 1"))
    return {"status": "ok"}
