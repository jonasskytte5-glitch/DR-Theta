"""JSON-formater (DTO'er) for REST API'et. Det er dem, der vises i API-dokumentationen på /docs."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from ..application.services import CommentView
from ..domain.models import Article, User
from ..domain.repositories import DebateSummary


def image_url(seed: str, width: int = 1400, height: int = 788) -> str:
    return f"https://picsum.photos/seed/{seed}/{width}/{height}"


# ---------- Fejl ----------
class ErrorOut(BaseModel):
    detail: str = Field(examples=["Du kan kun redigere dine egne kommentarer."])


# ---------- Login / bruger ----------
class LoginIn(BaseModel):
    username: str = Field(examples=["anne.larsen"], description="Brugernavn til det simulerede MitID-login.")


class UserOut(BaseModel):
    id: int
    full_name: str = Field(examples=["Anne Larsen"])
    initials: str = Field(examples=["AL"])
    verified: bool = Field(description="Verificeret med MitID")

    @classmethod
    def from_domain(cls, user: User) -> UserOut:
        assert user.id is not None
        return cls(id=user.id, full_name=str(user.full_name), initials=user.full_name.initials, verified=user.verified)


class SessionOut(BaseModel):
    token: str = Field(description="Sendes som 'Authorization: Bearer <token>' ved efterfølgende kald.")
    user: UserOut


# ---------- Artikler ----------
class ArticleSummaryOut(BaseModel):
    id: int
    kicker: str
    title: str
    image_url: str

    @classmethod
    def from_domain(cls, a: Article) -> ArticleSummaryOut:
        return cls(id=a.id, kicker=a.kicker, title=a.title, image_url=image_url(a.image_seed, 900, 506))


class ArticleOut(BaseModel):
    id: int
    kicker: str
    title: str
    lead: str
    body: list[str] = Field(description="Afsnit. Et afsnit, der starter med '## ', er en mellemrubrik.")
    author_name: str
    author_role: str
    image_url: str
    published_at: datetime

    @classmethod
    def from_domain(cls, a: Article) -> ArticleOut:
        return cls(
            id=a.id, kicker=a.kicker, title=a.title, lead=a.lead, body=a.body,
            author_name=a.author_name, author_role=a.author_role,
            image_url=image_url(a.image_seed), published_at=a.published_at,
        )


# ---------- Kommentarer ----------
class CommentIn(BaseModel):
    text: str = Field(examples=["Godt at se en debat, hvor alle står ved deres navn."],
                      description="1–1000 tegn (forretningsregel R2).")


class AuthorOut(BaseModel):
    full_name: str
    initials: str
    verified: bool


class CommentOut(BaseModel):
    id: int
    article_id: int
    author: AuthorOut
    text: str
    created_at: datetime
    updated_at: datetime | None
    like_count: int
    liked_by_me: bool = Field(description="Har den indloggede bruger liket kommentaren?")
    is_mine: bool = Field(description="Er kommentaren skrevet af den indloggede bruger?")

    @classmethod
    def from_view(cls, v: CommentView) -> CommentOut:
        return cls(
            id=v.id, article_id=v.article_id,
            author=AuthorOut(full_name=v.author_name, initials=v.author_initials, verified=v.author_verified),
            text=v.text, created_at=v.created_at, updated_at=v.updated_at,
            like_count=v.like_count, liked_by_me=v.liked_by_me, is_mine=v.is_mine,
        )


# ---------- Debatter ----------
class DebateOut(BaseModel):
    article_id: int
    kicker: str
    title: str
    comment_count: int
    last_comment_at: datetime | None

    @classmethod
    def from_domain(cls, d: DebateSummary) -> DebateOut:
        return cls(article_id=d.article_id, kicker=d.kicker, title=d.title,
                   comment_count=d.comment_count, last_comment_at=d.last_comment_at)
