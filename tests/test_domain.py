"""Unit-tests af forretningsreglerne R1–R5 i domænet (ingen database, ingen HTTP)."""
from datetime import datetime, timezone

import pytest

from backend.application.ports import IdentityVerificationError
from backend.domain.models import (
    Article,
    Comment,
    CommentText,
    FullName,
    InvalidCommentError,
    InvalidNameError,
    NotAuthorError,
    NotVerifiedError,
    SelfLikeError,
    User,
)
from backend.infrastructure.mitid import SimulatedMitId

ARTICLE = Article(id=1, kicker="Indland", title="T", lead="L", body=["B"], author_name="A B",
                  author_role="R", image_seed="s", published_at=datetime.now(timezone.utc))


def make_user(user_id: int, name: str = "Anne Larsen", verified: bool = True) -> User:
    return User(id=user_id, username=f"u{user_id}", full_name=FullName(name), verified=verified)


# R5 ---------------------------------------------------------------
def test_full_name_requires_first_and_last_name():
    assert FullName("  Anne   Larsen ").value == "Anne Larsen"
    assert FullName("Mette Kjærgaard Holm").initials == "MH"
    with pytest.raises(InvalidNameError):
        FullName("Anne")


# R2 ---------------------------------------------------------------
@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_comment_text_must_be_1_to_1000_chars(text):
    with pytest.raises(InvalidCommentError):
        CommentText(text)


def test_comment_text_is_trimmed():
    assert CommentText("  hej  ").value == "hej"
    assert len(CommentText("x" * 1000).value) == 1000


# R1 ---------------------------------------------------------------
def test_only_verified_users_can_write():
    with pytest.raises(NotVerifiedError):
        Comment.write(make_user(1, verified=False), ARTICLE, "Hej")
    comment = Comment.write(make_user(1), ARTICLE, "Hej")
    assert comment.author_id == 1 and comment.article_id == 1


# R3 ---------------------------------------------------------------
def test_only_author_can_edit_and_delete():
    author, other = make_user(1), make_user(2, "Bo Berg")
    comment = Comment.write(author, ARTICLE, "Første udgave")

    comment.edit(author, "Anden udgave")
    assert comment.text.value == "Anden udgave" and comment.updated_at is not None

    with pytest.raises(NotAuthorError):
        comment.edit(other, "Hacket")
    with pytest.raises(NotAuthorError):
        comment.ensure_can_be_deleted_by(other)
    comment.ensure_can_be_deleted_by(author)  # ingen fejl


# R4 ---------------------------------------------------------------
def test_like_rules():
    author, other = make_user(1), make_user(2, "Bo Berg")
    comment = Comment.write(author, ARTICLE, "Hej")

    with pytest.raises(SelfLikeError):
        comment.like(author)

    comment.like(other)
    comment.like(other)  # idempotent – tæller kun én gang
    assert comment.like_count == 1 and comment.is_liked_by(other)

    comment.unlike(other)
    assert comment.like_count == 0


# Simuleret MitID -------------------------------------------------
@pytest.mark.parametrize("username, expected", [
    ("anne.larsen", "Anne Larsen"),
    ("ANNE_larsen", "Anne Larsen"),
    ("anne.larsen@mail.dk", "Anne Larsen"),
    ("mette kjærgaard holm", "Mette Kjærgaard Holm"),
])
def test_simulated_mitid_builds_full_name(username, expected):
    assert SimulatedMitId().verify(username).value == expected


def test_simulated_mitid_adds_surname_to_single_name():
    assert len(SimulatedMitId().verify("mads").value.split()) == 2


def test_simulated_mitid_rejects_too_short_username():
    with pytest.raises(IdentityVerificationError):
        SimulatedMitId().verify("a1")
