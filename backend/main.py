"""Samler lagene og starter webserveren.

    Browser (frontend/)  --HTTP/JSON-->  FastAPI (api/)  -->  services (application/)
                                                          -->  domæne (domain/)
                                                          -->  SQLite + simuleret MitID (infrastructure/)

Start:  python run.py   →   http://localhost:8000   (API-dokumentation: http://localhost:8000/docs)
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.routes import Services, router
from .application.ports import IdentityVerificationError
from .application.services import AuthenticationError, AuthService, DebateService, NotFoundError
from .domain.models import (
    DomainError,
    InvalidCommentError,
    InvalidNameError,
    NotAuthorError,
    NotVerifiedError,
    SelfLikeError,
)
from .infrastructure.database import Database
from .infrastructure.mitid import SimulatedMitId
from .infrastructure.repositories import (
    SqliteArticleRepository,
    SqliteCommentRepository,
    SqliteSessionRepository,
    SqliteUserRepository,
)
from .infrastructure.seed import seed_database

ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT / "frontend"
DEFAULT_DB = Path(os.environ.get("THETA_DB", ROOT / "data" / "theta.db"))

# Fejl → HTTP-statuskode (4xx = klienten har gjort noget forkert)
ERROR_STATUS: list[tuple[type[Exception], int]] = [
    (AuthenticationError, 401),
    (NotVerifiedError, 403),
    (NotAuthorError, 403),
    (NotFoundError, 404),
    (SelfLikeError, 409),
    (InvalidCommentError, 422),
    (InvalidNameError, 422),
    (IdentityVerificationError, 422),
    (DomainError, 400),
]

DESCRIPTION = """
REST API for debatten under DR-artikler, hvor alle logger ind med **MitID via Theta** og
debatterer med deres fulde navn. Studieprojekt – ikke et DR-produkt. Login er simuleret.

**Sådan prøver du det her:** kald `POST /api/sessions` med fx `{"username": "anne.larsen"}`,
kopiér `token`, klik **Authorize** og indsæt token. Så kan du skrive, redigere, slette og like.
"""


def create_app(db_path: Path | str = DEFAULT_DB, seed: bool = True) -> FastAPI:
    db = Database(Path(db_path))
    db.init_schema()
    if seed:
        seed_database(db)

    users = SqliteUserRepository(db)
    services = Services(
        auth=AuthService(users, SqliteSessionRepository(db), SimulatedMitId()),
        debate=DebateService(SqliteArticleRepository(db), SqliteCommentRepository(db), users),
    )

    app = FastAPI(title="DR - Theta Debat API", version="1.0.0", description=DESCRIPTION)
    app.state.services = services

    def make_handler(status: int):
        async def handler(_: Request, exc: Exception) -> JSONResponse:
            headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
            return JSONResponse(status_code=status, content={"detail": str(exc)}, headers=headers)
        return handler

    for exc_type, status in ERROR_STATUS:
        app.add_exception_handler(exc_type, make_handler(status))

    app.include_router(router, prefix="/api")

    # Frontend (HTML/CSS/JS) serveres fra samme webserver, så alt kører på ét localhost-port.
    if FRONTEND_DIR.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

    return app
