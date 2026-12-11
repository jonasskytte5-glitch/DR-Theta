"""Repository-interfaces (porte). Domænet beskriver HVAD der skal gemmes – infrastrukturen HVORDAN.

Implementeringerne ligger i backend/infrastructure/repositories.py (SQLite).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from .models import Article, Comment, Session, User


class UserRepository(Protocol):
    def get(self, user_id: int) -> User | None: ...
    def get_by_username(self, username: str) -> User | None: ...
    def add(self, user: User) -> User: ...


class SessionRepository(Protocol):
    def get(self, token: str) -> Session | None: ...
    def add(self, session: Session) -> None: ...
    def delete(self, token: str) -> None: ...


class ArticleRepository(Protocol):
    def list(self) -> list[Article]: ...
    def get(self, article_id: int) -> Article | None: ...


@dataclass(frozen=True)
class DebateSummary:
    """Læsemodel: en debat set udefra (artikel + aktivitet)."""

    article_id: int
    kicker: str
    title: str
    comment_count: int
    last_comment_at: datetime | None


class CommentRepository(Protocol):
    def list_for_article(self, article_id: int) -> list[Comment]: ...
    def get(self, comment_id: int) -> Comment | None: ...
    def add(self, comment: Comment) -> Comment: ...
    def save(self, comment: Comment) -> None: ...
    def delete(self, comment_id: int) -> None: ...
    def debate_summaries(self) -> list[DebateSummary]: ...
