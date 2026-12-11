"""Use cases for DR - Theta-debatten.

Hver offentlig metode svarer til en proces i DFD level 1 (se docs/design.md):
    1.1 Log ind med MitID         AuthService.login
    1.2 Hent debat                DebateService.list_comments
    1.3 Skriv kommentar           DebateService.post_comment
    1.4 Rediger / slet kommentar  DebateService.edit_comment / delete_comment
    1.5 Synes godt om             DebateService.like / unlike
    1.6 Vis seneste debatter      DebateService.list_debates
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime

from ..domain.models import Article, Comment, Session, User
from ..domain.repositories import (
    ArticleRepository,
    CommentRepository,
    DebateSummary,
    SessionRepository,
    UserRepository,
)
from .ports import IdentityProvider


class NotFoundError(Exception):
    """Den efterspurgte ressource findes ikke."""


class AuthenticationError(Exception):
    """Brugeren er ikke logget ind (manglende eller ugyldig session)."""


@dataclass(frozen=True)
class CommentView:
    """Kommentar, som en bestemt læser ser den (inkl. 'er det min?' og 'har jeg liket?')."""

    id: int
    article_id: int
    author_name: str
    author_initials: str
    author_verified: bool
    text: str
    created_at: datetime
    updated_at: datetime | None
    like_count: int
    liked_by_me: bool
    is_mine: bool


# ---------------------------------------------------------------------------
# 1.1 Log ind med MitID
# ---------------------------------------------------------------------------
class AuthService:
    def __init__(self, users: UserRepository, sessions: SessionRepository, identity: IdentityProvider):
        self._users = users
        self._sessions = sessions
        self._identity = identity

    def login(self, username: str) -> tuple[Session, User]:
        """Verificér via MitID, find eller opret brugeren, og opret en session."""
        full_name = self._identity.verify(username)          # kaster IdentityVerificationError
        key = username.strip().lower()
        user = self._users.get_by_username(key)
        if user is None:
            user = self._users.add(User(id=None, username=key, full_name=full_name, verified=True))
        session = Session(token=secrets.token_urlsafe(32), user_id=user.id)  # type: ignore[arg-type]
        self._sessions.add(session)
        return session, user

    def current_user(self, token: str | None) -> User | None:
        if not token:
            return None
        session = self._sessions.get(token)
        return self._users.get(session.user_id) if session else None

    def require_user(self, token: str | None) -> User:
        user = self.current_user(token)
        if user is None:
            raise AuthenticationError("Du skal være logget ind med MitID via Theta.")
        return user

    def logout(self, token: str) -> None:
        self._sessions.delete(token)


# ---------------------------------------------------------------------------
# 1.2 – 1.6 Debatten
# ---------------------------------------------------------------------------
class DebateService:
    def __init__(self, articles: ArticleRepository, comments: CommentRepository, users: UserRepository):
        self._articles = articles
        self._comments = comments
        self._users = users

    # --- artikler ---
    def list_articles(self) -> list[Article]:
        return self._articles.list()

    def get_article(self, article_id: int) -> Article:
        article = self._articles.get(article_id)
        if article is None:
            raise NotFoundError(f"Artikel {article_id} findes ikke.")
        return article

    # --- 1.2 Hent debat ---
    def list_comments(self, article_id: int, viewer: User | None) -> list[CommentView]:
        self.get_article(article_id)
        comments = self._comments.list_for_article(article_id)
        return [self._to_view(c, viewer) for c in comments]

    # --- 1.3 Skriv kommentar ---
    def post_comment(self, article_id: int, author: User, text: str) -> CommentView:
        article = self.get_article(article_id)
        comment = Comment.write(author, article, text)       # R1 + R2 i domænet
        saved = self._comments.add(comment)
        return self._to_view(saved, author)

    # --- 1.4 Rediger / slet ---
    def edit_comment(self, comment_id: int, user: User, text: str) -> CommentView:
        comment = self._get_comment(comment_id)
        comment.edit(user, text)                             # R3 + R2
        self._comments.save(comment)
        return self._to_view(comment, user)

    def delete_comment(self, comment_id: int, user: User) -> None:
        comment = self._get_comment(comment_id)
        comment.ensure_can_be_deleted_by(user)               # R3
        self._comments.delete(comment_id)

    # --- 1.5 Synes godt om ---
    def like(self, comment_id: int, user: User) -> CommentView:
        comment = self._get_comment(comment_id)
        comment.like(user)                                   # R1 + R4
        self._comments.save(comment)
        return self._to_view(comment, user)

    def unlike(self, comment_id: int, user: User) -> CommentView:
        comment = self._get_comment(comment_id)
        comment.unlike(user)
        self._comments.save(comment)
        return self._to_view(comment, user)

    # --- 1.6 Vis seneste debatter ---
    def list_debates(self) -> list[DebateSummary]:
        return self._comments.debate_summaries()

    # --- hjælpere ---
    def _get_comment(self, comment_id: int) -> Comment:
        comment = self._comments.get(comment_id)
        if comment is None:
            raise NotFoundError(f"Kommentar {comment_id} findes ikke.")
        return comment

    def _to_view(self, comment: Comment, viewer: User | None) -> CommentView:
        author = self._users.get(comment.author_id)
        if author is None:  # bør ikke kunne ske pga. fremmednøgler
            raise NotFoundError(f"Forfatter {comment.author_id} findes ikke.")
        assert comment.id is not None
        return CommentView(
            id=comment.id,
            article_id=comment.article_id,
            author_name=str(author.full_name),
            author_initials=author.full_name.initials,
            author_verified=author.verified,
            text=str(comment.text),
            created_at=comment.created_at,
            updated_at=comment.updated_at,
            like_count=comment.like_count,
            liked_by_me=comment.is_liked_by(viewer),
            is_mine=comment.is_written_by(viewer),
        )
