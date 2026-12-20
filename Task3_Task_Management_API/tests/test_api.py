import json

import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    return app.test_client()


def register(client, email="ravi@mail.com", password="secret123"):
    r = client.post("/api/auth/register", json={"name": "Ravi", "email": email, "password": password})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json['token']}"}


@pytest.fixture
def auth(client):
    return register(client)


def add(client, auth, title="Task", **kw):
    r = client.post("/api/tasks", json={"title": title, **kw}, headers=auth)
    assert r.status_code == 201, r.json
    return r.json


def titles(r):
    return [t["title"] for t in r.json["data"]]


def test_auth_flow(client):
    assert client.post("/api/auth/register", json={"name": "A", "email": "bad",
                                                   "password": "short"}).status_code == 422
    headers = register(client)
    assert client.post("/api/auth/register", json={"name": "R", "email": "ravi@mail.com",
                                                   "password": "secret123"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "ravi@mail.com",
                                                "password": "wrong"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "ravi@mail.com", "password": "secret123"})
    assert r.status_code == 200 and "token" in r.json
    assert client.get("/api/auth/me", headers=headers).json["email"] == "ravi@mail.com"


def test_protected_routes_need_token(client):
    assert client.get("/api/tasks").status_code == 401
    assert client.get("/api/tasks", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_task_crud(client, auth):
    t = add(client, auth, "Write report", priority="high", category="Work", due_date="2030-01-01")
    assert t["status"] == "pending" and t["priority"] == "high" and t["is_overdue"] is False
    tid = t["id"]
    assert client.get(f"/api/tasks/{tid}", headers=auth).json["title"] == "Write report"
    r = client.patch(f"/api/tasks/{tid}", json={"priority": "low"}, headers=auth)
    assert r.json["priority"] == "low" and r.json["category"] == "Work"
    r = client.put(f"/api/tasks/{tid}", json={"title": "Report v2"}, headers=auth)
    assert r.json["category"] is None and r.json["priority"] == "medium"   # PUT resets omitted fields
    assert client.put(f"/api/tasks/{tid}", json={"priority": "low"}, headers=auth).status_code == 422
    assert client.patch(f"/api/tasks/{tid}", json={}, headers=auth).status_code == 400
    assert client.delete(f"/api/tasks/{tid}", headers=auth).status_code == 204
    assert client.get(f"/api/tasks/{tid}", headers=auth).status_code == 404
    assert client.delete(f"/api/tasks/{tid}", headers=auth).status_code == 404


def test_mark_completed_and_pending(client, auth):
    tid = add(client, auth)["id"]
    r = client.patch(f"/api/tasks/{tid}/complete", headers=auth)
    assert r.status_code == 200 and r.json["status"] == "completed" and r.json["completed_at"]
    r = client.patch(f"/api/tasks/{tid}/pending", headers=auth)
    assert r.json["status"] == "pending" and r.json["completed_at"] is None
    r = client.patch(f"/api/tasks/{tid}", json={"status": "completed"}, headers=auth)
    assert r.json["completed_at"] is not None
    assert add(client, auth, "Already done", status="completed")["completed_at"]
    assert client.patch("/api/tasks/999/complete", headers=auth).status_code == 404


def test_validation(client, auth):
    r = client.post("/api/tasks", json={"title": "", "priority": "urgent", "status": "done",
                                        "due_date": "31-12-2026", "color": "red"}, headers=auth)
    assert r.status_code == 422
    assert {"title", "priority", "status", "due_date", "color"} <= set(r.json["error"]["details"])
    assert client.post("/api/tasks", json={}, headers=auth).status_code == 422
    assert client.post("/api/tasks", data="nope", headers=auth).status_code == 400
    assert client.post("/api/tasks", json=["x"], headers=auth).status_code == 400


def test_search_and_filter(client, auth):
    a = add(client, auth, "Buy milk", category="Home", priority="low")
    add(client, auth, "Finish report", description="quarterly numbers", category="Work", priority="high")
    add(client, auth, "Call mom", category="home", due_date="2020-01-01")
    client.patch(f"/api/tasks/{a['id']}/complete", headers=auth)

    assert titles(client.get("/api/tasks?status=completed", headers=auth)) == ["Buy milk"]
    assert len(client.get("/api/tasks?status=pending", headers=auth).json["data"]) == 2
    assert titles(client.get("/api/tasks?q=milk", headers=auth)) == ["Buy milk"]
    assert titles(client.get("/api/tasks?q=quarterly", headers=auth)) == ["Finish report"]
    assert len(client.get("/api/tasks?category=HOME", headers=auth).json["data"]) == 2
    assert titles(client.get("/api/tasks?priority=high", headers=auth)) == ["Finish report"]
    assert titles(client.get("/api/tasks?overdue=true", headers=auth)) == ["Call mom"]
    assert titles(client.get("/api/tasks?due_before=2021-01-01", headers=auth)) == ["Call mom"]
    assert titles(client.get("/api/tasks?status=pending&category=work", headers=auth)) == ["Finish report"]
    for bad in ("status=done", "priority=x", "overdue=maybe", "due_before=soon"):
        assert client.get(f"/api/tasks?{bad}", headers=auth).status_code == 400


def test_sort_and_pagination(client, auth):
    add(client, auth, "B task", priority="medium", due_date="2030-02-01")
    add(client, auth, "A task", priority="high")
    add(client, auth, "C task", priority="low", due_date="2030-01-01")
    assert titles(client.get("/api/tasks?sort=title", headers=auth)) == ["A task", "B task", "C task"]
    assert titles(client.get("/api/tasks?sort=priority&order=desc", headers=auth)) == ["A task", "B task", "C task"]
    assert titles(client.get("/api/tasks?sort=due_date", headers=auth)) == ["C task", "B task", "A task"]
    assert titles(client.get("/api/tasks?sort=due_date&order=desc", headers=auth)) == ["B task", "C task", "A task"]
    assert titles(client.get("/api/tasks", headers=auth)) == ["C task", "A task", "B task"]  # newest first
    r = client.get("/api/tasks?per_page=2&page=2", headers=auth)
    assert len(r.json["data"]) == 1 and r.json["meta"]["pages"] == 2 and r.json["meta"]["total"] == 3
    assert client.get("/api/tasks?sort=password", headers=auth).status_code == 400
    assert client.get("/api/tasks?page=0", headers=auth).status_code == 400
    assert client.get("/api/tasks?per_page=abc", headers=auth).status_code == 400


def test_users_cannot_see_each_others_tasks(client, auth):
    tid = add(client, auth, "Private")["id"]
    other = register(client, email="other@mail.com")
    assert client.get("/api/tasks", headers=other).json["meta"]["total"] == 0
    assert client.get(f"/api/tasks/{tid}", headers=other).status_code == 404
    assert client.patch(f"/api/tasks/{tid}/complete", headers=other).status_code == 404
    assert client.delete(f"/api/tasks/{tid}", headers=other).status_code == 404


def test_documentation_is_served(client):
    r = client.get("/docs")
    assert r.status_code == 200 and b"swagger-ui" in r.data
    spec = client.get("/api/openapi.json").json
    assert spec["openapi"].startswith("3.") and "/api/tasks/{task_id}/complete" in spec["paths"]
    with open("docs/postman_collection.json") as f:
        assert json.load(f)["info"]["name"] == "Task Management API"
