"""REST-endpoints. CRUD → HTTP: Create=POST, Read=GET, Update=PUT, Delete=DELETE.

Ressourcer (URI'er) – alle under /api:
    /sessions                      login (POST) og logout (DELETE /sessions/current)
    /users/me                      den indloggede bruger
    /articles, /articles/{id}      artikler
    /articles/{id}/comments        debatten under en artikel
    /comments/{id}                 én kommentar
    /comments/{id}/likes           "synes godt om"
    /debates                       seneste debatter (til DR - THETA-siden)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..application.services import AuthService, DebateService
from ..domain.models import User
from .schemas import (
    ArticleOut,
    ArticleSummaryOut,
    CommentIn,
    CommentOut,
    DebateOut,
    ErrorOut,
    LoginIn,
    SessionOut,
    UserOut,
)


@dataclass
class Services:
    auth: AuthService
    debate: DebateService


# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------
bearer_scheme = HTTPBearer(auto_error=False, description="Token fra POST /api/sessions")


def get_services(request: Request) -> Services:
    return request.app.state.services


def get_token(creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]) -> str | None:
    return creds.credentials if creds else None


def get_optional_user(
    token: Annotated[str | None, Depends(get_token)],
    services: Annotated[Services, Depends(get_services)],
) -> User | None:
    return services.auth.current_user(token)


def get_current_user(
    token: Annotated[str | None, Depends(get_token)],
    services: Annotated[Services, Depends(get_services)],
) -> User:
    return services.auth.require_user(token)


ServicesDep = Annotated[Services, Depends(get_services)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]

E401 = {401: {"model": ErrorOut, "description": "Ikke logget ind"}}
E403 = {403: {"model": ErrorOut, "description": "Ikke tilladt (forretningsregel)"}}
E404 = {404: {"model": ErrorOut, "description": "Findes ikke"}}
E409 = {409: {"model": ErrorOut, "description": "Konflikt med forretningsregel"}}
E422 = {422: {"model": ErrorOut, "description": "Ugyldige data"}}

router = APIRouter()


# ---------------------------------------------------------------------------
# Login (proces 1.1)
# ---------------------------------------------------------------------------
@router.post("/sessions", response_model=SessionOut, status_code=201, tags=["Login"],
             summary="Log ind med (simuleret) MitID via Theta", responses={**E422})
def login(body: LoginIn, services: ServicesDep) -> SessionOut:
    session, user = services.auth.login(body.username)
    return SessionOut(token=session.token, user=UserOut.from_domain(user))


@router.delete("/sessions/current", status_code=204, tags=["Login"], summary="Log ud", responses={**E401})
def logout(token: Annotated[str | None, Depends(get_token)], services: ServicesDep) -> Response:
    services.auth.require_user(token)
    services.auth.logout(token)  # type: ignore[arg-type]
    return Response(status_code=204)


@router.get("/users/me", response_model=UserOut, tags=["Login"], summary="Hvem er logget ind?", responses={**E401})
def me(user: CurrentUser) -> UserOut:
    return UserOut.from_domain(user)


# ---------------------------------------------------------------------------
# Artikler
# ---------------------------------------------------------------------------
@router.get("/articles", response_model=list[ArticleSummaryOut], tags=["Artikler"], summary="Alle artikler")
def list_articles(services: ServicesDep) -> list[ArticleSummaryOut]:
    return [ArticleSummaryOut.from_domain(a) for a in services.debate.list_articles()]


@router.get("/articles/{article_id}", response_model=ArticleOut, tags=["Artikler"],
            summary="Én artikel", responses={**E404})
def get_article(article_id: int, services: ServicesDep) -> ArticleOut:
    return ArticleOut.from_domain(services.debate.get_article(article_id))


# ---------------------------------------------------------------------------
# Kommentarer (CRUD – proces 1.2, 1.3, 1.4)
# ---------------------------------------------------------------------------
@router.get("/articles/{article_id}/comments", response_model=list[CommentOut], tags=["Debat"],
            summary="Read: hent debatten (nyeste først)", responses={**E404})
def list_comments(article_id: int, services: ServicesDep, viewer: OptionalUser) -> list[CommentOut]:
    return [CommentOut.from_view(v) for v in services.debate.list_comments(article_id, viewer)]


@router.post("/articles/{article_id}/comments", response_model=CommentOut, status_code=201, tags=["Debat"],
             summary="Create: skriv en kommentar", responses={**E401, **E403, **E404, **E422})
def post_comment(article_id: int, body: CommentIn, services: ServicesDep, user: CurrentUser) -> CommentOut:
    return CommentOut.from_view(services.debate.post_comment(article_id, user, body.text))


@router.put("/comments/{comment_id}", response_model=CommentOut, tags=["Debat"],
            summary="Update: rediger din egen kommentar", responses={**E401, **E403, **E404, **E422})
def edit_comment(comment_id: int, body: CommentIn, services: ServicesDep, user: CurrentUser) -> CommentOut:
    return CommentOut.from_view(services.debate.edit_comment(comment_id, user, body.text))


@router.delete("/comments/{comment_id}", status_code=204, tags=["Debat"],
               summary="Delete: slet din egen kommentar", responses={**E401, **E403, **E404})
def delete_comment(comment_id: int, services: ServicesDep, user: CurrentUser) -> Response:
    services.debate.delete_comment(comment_id, user)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Likes (proces 1.5)
# ---------------------------------------------------------------------------
@router.post("/comments/{comment_id}/likes", response_model=CommentOut, tags=["Debat"],
             summary="Synes godt om en kommentar", responses={**E401, **E403, **E404, **E409})
def like_comment(comment_id: int, services: ServicesDep, user: CurrentUser) -> CommentOut:
    return CommentOut.from_view(services.debate.like(comment_id, user))


@router.delete("/comments/{comment_id}/likes", response_model=CommentOut, tags=["Debat"],
               summary="Fjern dit 'synes godt om'", responses={**E401, **E404})
def unlike_comment(comment_id: int, services: ServicesDep, user: CurrentUser) -> CommentOut:
    return CommentOut.from_view(services.debate.unlike(comment_id, user))


# ---------------------------------------------------------------------------
# Debatter (proces 1.6)
# ---------------------------------------------------------------------------
@router.get("/debates", response_model=list[DebateOut], tags=["Debat"], summary="Seneste debatter fra DR-artikler")
def list_debates(services: ServicesDep) -> list[DebateOut]:
    return [DebateOut.from_domain(d) for d in services.debate.list_debates()]
