import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    return app.test_client()


def student(i=1, **kw):
    base = {"first_name": "Asha", "last_name": "Kumar", "email": f"asha{i}@mail.com",
            "department": "IT"}
    return {**base, **kw}


COURSE = {"code": "cs101", "title": "Intro to CS", "credits": 4}


def test_student_crud(client):
    r = client.post("/api/students", json=student())
    assert r.status_code == 201
    sid = r.json["id"]
    assert client.get(f"/api/students/{sid}").json["email"] == "asha1@mail.com"
    r = client.patch(f"/api/students/{sid}", json={"department": "CSE"})
    assert r.json["department"] == "CSE"
    assert client.put(f"/api/students/{sid}", json={"first_name": "X"}).status_code == 422
    assert client.delete(f"/api/students/{sid}").status_code == 204
    assert client.get(f"/api/students/{sid}").status_code == 404


def test_validation_and_duplicates(client):
    r = client.post("/api/students", json={"first_name": "1", "email": "bad"})
    assert r.status_code == 422
    assert {"first_name", "last_name", "email"} <= set(r.json["error"]["details"])
    client.post("/api/students", json=student())
    assert client.post("/api/students", json=student()).status_code == 409
    assert client.post("/api/students", data="nope").status_code == 400
    assert client.post("/api/courses", json={**COURSE, "credits": 99}).status_code == 422


def test_search_filter_sort_pagination(client):
    for i, (name, dept) in enumerate([("Zed", "IT"), ("Amy", "IT"), ("Bob", "CSE")]):
        client.post("/api/students", json=student(i, first_name=name, department=dept))
    r = client.get("/api/students?department=it&sort=first_name&order=desc")
    assert [s["first_name"] for s in r.json["data"]] == ["Zed", "Amy"]
    assert client.get("/api/students?q=bob").json["meta"]["total"] == 1
    r = client.get("/api/students?per_page=2&page=2")
    assert len(r.json["data"]) == 1 and r.json["meta"]["pages"] == 2
    assert client.get("/api/students?sort=password").status_code == 400
    assert client.get("/api/students?page=abc").status_code == 400


def test_enrollment_flow(client):
    sid = client.post("/api/students", json=student()).json["id"]
    cid = client.post("/api/courses", json=COURSE).json["id"]
    assert client.post("/api/courses", json=COURSE).status_code == 409
    r = client.post("/api/enrollments", json={"student_id": sid, "course_id": cid})
    assert r.status_code == 201 and r.json["course_code"] == "CS101"
    eid = r.json["id"]
    assert client.post("/api/enrollments", json={"student_id": sid, "course_id": cid}).status_code == 409
    assert client.post("/api/enrollments", json={"student_id": 99, "course_id": cid}).status_code == 404
    r = client.patch(f"/api/enrollments/{eid}", json={"status": "completed", "grade": "A"})
    assert r.json["grade"] == "A"
    assert client.get(f"/api/students/{sid}/enrollments").json["meta"]["total"] == 1
    assert client.get("/api/enrollments?status=completed").json["meta"]["total"] == 1
    # deleting a student cascades to enrollments
    client.delete(f"/api/students/{sid}")
    assert client.get(f"/api/enrollments/{eid}").status_code == 404
