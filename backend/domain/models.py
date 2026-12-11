"""Domænemodel for DR - Theta-debatten (Domain-Driven Design).

Ubiquitous language (fælles sprog) – se docs/design.md:
    Bruger       En person, der er logget ind via Theta med MitID.
    Fuldt navn   Brugerens rigtige navn fra MitID (mindst fornavn + efternavn).
    Artikel      En DR-artikel, som debatten hører til.
    Kommentar    Et indlæg i debatten under en artikel.
    Like         En brugers "synes godt om" på en anden brugers kommentar.
    Session      Et login, der giver adgang til at debattere.

Forretningsregler (håndhæves her – ikke i API'et eller databasen):
    R1  Kun MitID-verificerede brugere kan skrive og like.
    R2  En kommentar skal indeholde 1–1000 tegn.
    R3  Kun forfatteren kan redigere eller slette sin kommentar.
    R4  Man kan ikke like sin egen kommentar, og kun like en kommentar én gang.
    R5  Et fuldt navn består af mindst to navne.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

MAX_COMMENT_LENGTH = 1000


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Domænefejl – brud på forretningsreglerne
# ---------------------------------------------------------------------------
class DomainError(Exception):
    """Basisklasse for brud på en forretningsregel."""


class InvalidNameError(DomainError):
    """R5: Navnet er ikke et fuldt navn."""


class InvalidCommentError(DomainError):
    """R2: Kommentarteksten er tom eller for lang."""


class NotVerifiedError(DomainError):
    """R1: Brugeren er ikke verificeret med MitID."""


class NotAuthorError(DomainError):
    """R3: Brugeren er ikke forfatter til kommentaren."""


class SelfLikeError(DomainError):
    """R4: Brugeren forsøger at like sin egen kommentar."""


# ---------------------------------------------------------------------------
# Værdiobjekter (value objects) – uforanderlige og validerer sig selv
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FullName:
    value: str

    def __post_init__(self) -> None:
        parts = self.value.split()
        if len(parts) < 2:
            raise InvalidNameError("Et fuldt navn skal bestå af mindst fornavn og efternavn.")
        object.__setattr__(self, "value", " ".join(parts))

    @property
    def initials(self) -> str:
        parts = self.value.split()
        return (parts[0][0] + parts[-1][0]).upper()

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class CommentText:
    value: str

    def __post_init__(self) -> None:
        text = self.value.strip()
        if not text:
            raise InvalidCommentError("En kommentar kan ikke være tom.")
        if len(text) > MAX_COMMENT_LENGTH:
            raise InvalidCommentError(f"En kommentar må højst være {MAX_COMMENT_LENGTH} tegn.")
        object.__setattr__(self, "value", text)

    def __str__(self) -> str:
        return self.value


# ---------------------------------------------------------------------------
# Entiteter – har en identitet (id), der ikke ændrer sig
# ---------------------------------------------------------------------------
@dataclass
class User:
    id: int | None
    username: str
    full_name: FullName
    verified: bool
    created_at: datetime = field(default_factory=utc_now)

    def ensure_can_debate(self) -> None:
        """R1: Kun verificerede brugere må deltage aktivt i debatten."""
        if not self.verified:
            raise NotVerifiedError("Kun brugere, der er verificeret med MitID, kan deltage i debatten.")


@dataclass
class Session:
    token: str
    user_id: int
    created_at: datetime = field(default_factory=utc_now)


@dataclass
class Article:
    id: int
    kicker: str
    title: str
    lead: str
    body: list[str]
    author_name: str
    author_role: str
    image_seed: str
    published_at: datetime


@dataclass
class Comment:
    """Aggregatrod for en kommentar og dens likes."""

    id: int | None
    article_id: int
    author_id: int
    text: CommentText
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime | None = None
    liked_by: set[int] = field(default_factory=set)

    # --- fabrik ---
    @classmethod
    def write(cls, author: User, article: Article, text: str) -> Comment:
        """Opret en ny kommentar. Håndhæver R1 og R2."""
        author.ensure_can_debate()
        assert author.id is not None, "Forfatteren skal være gemt, før der kan skrives."
        return cls(id=None, article_id=article.id, author_id=author.id, text=CommentText(text))

    # --- forespørgsler ---
    def is_written_by(self, user: User | None) -> bool:
        return user is not None and user.id == self.author_id

    @property
    def like_count(self) -> int:
        return len(self.liked_by)

    def is_liked_by(self, user: User | None) -> bool:
        return user is not None and user.id in self.liked_by

    # --- kommandoer ---
    def edit(self, by: User, new_text: str) -> None:
        """R3 + R2: Kun forfatteren kan ændre teksten, og den skal stadig være gyldig."""
        if not self.is_written_by(by):
            raise NotAuthorError("Du kan kun redigere dine egne kommentarer.")
        self.text = CommentText(new_text)
        self.updated_at = utc_now()

    def ensure_can_be_deleted_by(self, user: User) -> None:
        """R3: Kun forfatteren kan slette."""
        if not self.is_written_by(user):
            raise NotAuthorError("Du kan kun slette dine egne kommentarer.")

    def like(self, by: User) -> None:
        """R1 + R4. At like igen ændrer intet (idempotent)."""
        by.ensure_can_debate()
        if self.is_written_by(by):
            raise SelfLikeError("Du kan ikke synes godt om din egen kommentar.")
        assert by.id is not None
        self.liked_by.add(by.id)

    def unlike(self, by: User) -> None:
        if by.id is not None:
            self.liked_by.discard(by.id)
