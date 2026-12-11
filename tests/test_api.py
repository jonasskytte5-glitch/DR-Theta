"""Integrationstests af REST API'et: HTTP-metode, URI, JSON-body og statuskode."""
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "test.db"))


def login(client: TestClient, username: str) -> dict:
    res = client.post("/api/sessions", json={"username": username})
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_read_articles_and_comments_without_login(client):
    articles = client.get("/api/articles")
    assert articles.status_code == 200 and len(articles.json()) == 5

    comments = client.get("/api/articles/1/comments")
    assert comments.status_code == 200
    first = comments.json()[0]
    assert first["author"]["full_name"] == "Mette Kjærgaard Holm"
    assert first["author"]["verified"] is True
    assert first["is_mine"] is False


def test_unknown_article_gives_404(client):
    assert client.get("/api/articles/999").status_code == 404
    assert client.get("/api/articles/999/comments").status_code == 404


def test_login_returns_token_and_full_name(client):
    res = client.post("/api/sessions", json={"username": "anne.larsen"})
    assert res.status_code == 201
    body = res.json()
    assert body["user"] == {"id": body["user"]["id"], "full_name": "Anne Larsen", "initials": "AL", "verified": True}

    me = client.get("/api/users/me", headers={"Authorization": f"Bearer {body['token']}"})
    assert me.status_code == 200 and me.json()["full_name"] == "Anne Larsen"


def test_login_with_invalid_username_gives_422(client):
    res = client.post("/api/sessions", json={"username": "1"})
    assert res.status_code == 422
    assert "bogstaver" in res.json()["detail"]


def test_writing_requires_login(client):
    res = client.post("/api/articles/1/comments", json={"text": "Hej"})
    assert res.status_code == 401
    assert res.headers["WWW-Authenticate"] == "Bearer"


def test_full_crud_flow(client):
    anne = login(client, "anne.larsen")

    # Create
    created = client.post("/api/articles/1/comments", json={"text": "  Min første kommentar  "}, headers=anne)
    assert created.status_code == 201
    comment = created.json()
    assert comment["text"] == "Min første kommentar"
    assert comment["author"]["full_name"] == "Anne Larsen" and comment["is_mine"] is True

    # Read – ny kommentar ligger øverst
    listed = client.get("/api/articles/1/comments", headers=anne).json()
    assert listed[0]["id"] == comment["id"] and listed[0]["is_mine"] is True

    # Update
    updated = client.put(f"/api/comments/{comment['id']}", json={"text": "Rettet"}, headers=anne)
    assert updated.status_code == 200
    assert updated.json()["text"] == "Rettet" and updated.json()["updated_at"] is not None

    # Delete
    assert client.delete(f"/api/comments/{comment['id']}", headers=anne).status_code == 204
    assert client.put(f"/api/comments/{comment['id']}", json={"text": "x"}, headers=anne).status_code == 404


def test_cannot_edit_or_delete_others_comments(client):
    anne = login(client, "anne.larsen")
    comment_id = client.get("/api/articles/1/comments").json()[0]["id"]  # Mettes kommentar

    assert client.put(f"/api/comments/{comment_id}", json={"text": "x"}, headers=anne).status_code == 403
    assert client.delete(f"/api/comments/{comment_id}", headers=anne).status_code == 403


def test_invalid_comment_text_gives_422(client):
    anne = login(client, "anne.larsen")
    assert client.post("/api/articles/1/comments", json={"text": "   "}, headers=anne).status_code == 422
    assert client.post("/api/articles/1/comments", json={"text": "x" * 1001}, headers=anne).status_code == 422


def test_likes(client):
    anne = login(client, "anne.larsen")
    bo = login(client, "bo.berg")
    comment = client.post("/api/articles/1/comments", json={"text": "Like mig"}, headers=anne).json()

    # R4: ikke sin egen
    assert client.post(f"/api/comments/{comment['id']}/likes", headers=anne).status_code == 409

    liked = client.post(f"/api/comments/{comment['id']}/likes", headers=bo)
    assert liked.status_code == 200
    assert liked.json()["like_count"] == 1 and liked.json()["liked_by_me"] is True

    again = client.post(f"/api/comments/{comment['id']}/likes", headers=bo).json()
    assert again["like_count"] == 1  # idempotent

    unliked = client.delete(f"/api/comments/{comment['id']}/likes", headers=bo).json()
    assert unliked["like_count"] == 0 and unliked["liked_by_me"] is False


def test_logout_invalidates_token(client):
    anne = login(client, "anne.larsen")
    assert client.delete("/api/sessions/current", headers=anne).status_code == 204
    assert client.get("/api/users/me", headers=anne).status_code == 401


def test_same_username_gives_same_user(client):
    first = client.post("/api/sessions", json={"username": "anne.larsen"}).json()["user"]["id"]
    second = client.post("/api/sessions", json={"username": "Anne.Larsen"}).json()["user"]["id"]
    assert first == second


def test_debates_are_sorted_by_latest_activity(client):
    anne = login(client, "anne.larsen")
    client.post("/api/articles/5/comments", json={"text": "Nyeste aktivitet"}, headers=anne)

    debates = client.get("/api/debates").json()
    assert debates[0]["article_id"] == 5
    assert all(d["comment_count"] >= 0 for d in debates)
