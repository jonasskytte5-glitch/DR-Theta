"""SQLite-implementeringer af repository-interfacene i backend/domain/repositories.py."""
from __future__ import annotations

import sqlite3

from ..domain.models import Article, Comment, CommentText, FullName, Session, User, utc_now
from ..domain.repositories import DebateSummary
from .database import Database, from_db, to_db


class SqliteUserRepository:
    def __init__(self, db: Database):
        self._db = db

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            full_name=FullName(row["full_name"]),
            verified=bool(row["verified"]),
            created_at=from_db(row["created_at"]),  # type: ignore[arg-type]
        )

    def get(self, user_id: int) -> User | None:
        with self._db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._row_to_user(row) if row else None

    def get_by_username(self, username: str) -> User | None:
        with self._db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return self._row_to_user(row) if row else None

    def add(self, user: User) -> User:
        with self._db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, full_name, verified, created_at) VALUES (?, ?, ?, ?)",
                (user.username, str(user.full_name), int(user.verified), to_db(user.created_at)),
            )
        user.id = cur.lastrowid
        return user


class SqliteSessionRepository:
    def __init__(self, db: Database):
        self._db = db

    def get(self, token: str) -> Session | None:
        with self._db.connect() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
        if not row:
            return None
        return Session(token=row["token"], user_id=row["user_id"], created_at=from_db(row["created_at"]))  # type: ignore[arg-type]

    def add(self, session: Session) -> None:
        with self._db.connect() as conn:
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (session.token, session.user_id, to_db(session.created_at)),
            )

    def delete(self, token: str) -> None:
        with self._db.connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


class SqliteArticleRepository:
    def __init__(self, db: Database):
        self._db = db

    @staticmethod
    def _row_to_article(row: sqlite3.Row) -> Article:
        return Article(
            id=row["id"],
            kicker=row["kicker"],
            title=row["title"],
            lead=row["lead"],
            body=row["body"].split("\n\n"),
            author_name=row["author_name"],
            author_role=row["author_role"],
            image_seed=row["image_seed"],
            published_at=from_db(row["published_at"]),  # type: ignore[arg-type]
        )

    def list(self) -> list[Article]:
        with self._db.connect() as conn:
            rows = conn.execute("SELECT * FROM articles ORDER BY published_at DESC").fetchall()
        return [self._row_to_article(r) for r in rows]

    def get(self, article_id: int) -> Article | None:
        with self._db.connect() as conn:
            row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
        return self._row_to_article(row) if row else None

    def add(self, article: Article) -> Article:
        with self._db.connect() as conn:
            cur = conn.execute(
                """INSERT INTO articles (kicker, title, lead, body, author_name, author_role, image_seed, published_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    article.kicker, article.title, article.lead, "\n\n".join(article.body),
                    article.author_name, article.author_role, article.image_seed, to_db(article.published_at),
                ),
            )
        article.id = cur.lastrowid  # type: ignore[assignment]
        return article


class SqliteCommentRepository:
    def __init__(self, db: Database):
        self._db = db

    @staticmethod
    def _row_to_comment(row: sqlite3.Row, liked_by: set[int]) -> Comment:
        return Comment(
            id=row["id"],
            article_id=row["article_id"],
            author_id=row["user_id"],
            text=CommentText(row["text"]),
            created_at=from_db(row["created_at"]),  # type: ignore[arg-type]
            updated_at=from_db(row["updated_at"]),
            liked_by=liked_by,
        )

    def list_for_article(self, article_id: int) -> list[Comment]:
        """Nyeste kommentar først."""
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM comments WHERE article_id = ? ORDER BY created_at DESC, id DESC",
                (article_id,),
            ).fetchall()
            like_rows = conn.execute(
                """SELECT l.comment_id, l.user_id FROM comment_likes l
                   JOIN comments c ON c.id = l.comment_id WHERE c.article_id = ?""",
                (article_id,),
            ).fetchall()
        likes: dict[int, set[int]] = {}
        for lr in like_rows:
            likes.setdefault(lr["comment_id"], set()).add(lr["user_id"])
        return [self._row_to_comment(r, likes.get(r["id"], set())) for r in rows]

    def get(self, comment_id: int) -> Comment | None:
        with self._db.connect() as conn:
            row = conn.execute("SELECT * FROM comments WHERE id = ?", (comment_id,)).fetchone()
            if not row:
                return None
            liked_by = {r["user_id"] for r in conn.execute(
                "SELECT user_id FROM comment_likes WHERE comment_id = ?", (comment_id,)
            )}
        return self._row_to_comment(row, liked_by)

    def add(self, comment: Comment) -> Comment:
        with self._db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO comments (article_id, user_id, text, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (comment.article_id, comment.author_id, str(comment.text),
                 to_db(comment.created_at), to_db(comment.updated_at)),
            )
            comment.id = cur.lastrowid
            self._sync_likes(conn, comment)
        return comment

    def save(self, comment: Comment) -> None:
        """Gem hele aggregatet: tekst, redigeringstidspunkt og likes."""
        with self._db.connect() as conn:
            conn.execute(
                "UPDATE comments SET text = ?, updated_at = ? WHERE id = ?",
                (str(comment.text), to_db(comment.updated_at), comment.id),
            )
            self._sync_likes(conn, comment)

    @staticmethod
    def _sync_likes(conn: sqlite3.Connection, comment: Comment) -> None:
        existing = {r["user_id"] for r in conn.execute(
            "SELECT user_id FROM comment_likes WHERE comment_id = ?", (comment.id,)
        )}
        for user_id in comment.liked_by - existing:
            conn.execute(
                "INSERT INTO comment_likes (comment_id, user_id, created_at) VALUES (?, ?, ?)",
                (comment.id, user_id, to_db(utc_now())),
            )
        for user_id in existing - comment.liked_by:
            conn.execute("DELETE FROM comment_likes WHERE comment_id = ? AND user_id = ?", (comment.id, user_id))

    def delete(self, comment_id: int) -> None:
        with self._db.connect() as conn:
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))

    def debate_summaries(self) -> list[DebateSummary]:
        """Artikler med debat – den mest aktive (seneste kommentar) først."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """SELECT a.id, a.kicker, a.title,
                          COUNT(c.id)       AS comment_count,
                          MAX(c.created_at) AS last_comment_at
                   FROM articles a
                   LEFT JOIN comments c ON c.article_id = a.id
                   GROUP BY a.id
                   ORDER BY last_comment_at IS NULL, last_comment_at DESC"""
            ).fetchall()
        return [
            DebateSummary(
                article_id=r["id"],
                kicker=r["kicker"],
                title=r["title"],
                comment_count=r["comment_count"],
                last_comment_at=from_db(r["last_comment_at"]),
            )
            for r in rows
        ]
