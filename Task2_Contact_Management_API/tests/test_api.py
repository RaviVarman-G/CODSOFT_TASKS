import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    return app.test_client()


def register(client, email="ravi@mail.com", password="secret123"):
    r = client.post("/api/auth/register",
                    json={"name": "Ravi", "email": email, "password": password})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json['token']}"}


@pytest.fixture
def auth(client):
    return register(client)


def contact(**kw):
    return {"name": "Asha Kumar", "email": "asha@mail.com", "phone": "+91 98765-43210",
            "company": "Infosys", **kw}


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
    assert client.get("/api/contacts").status_code == 401
    assert client.get("/api/contacts", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_contact_crud(client, auth):
    r = client.post("/api/contacts", json=contact(), headers=auth)
    assert r.status_code == 201 and r.json["phone"] == "+919876543210"
    cid = r.json["id"]
    assert client.get(f"/api/contacts/{cid}", headers=auth).json["name"] == "Asha Kumar"
    r = client.patch(f"/api/contacts/{cid}", json={"company": "TCS"}, headers=auth)
    assert r.json["company"] == "TCS"
    r = client.put(f"/api/contacts/{cid}", json={"name": "Asha K", "email": "asha@mail.com"},
                   headers=auth)
    assert r.json["company"] is None and r.json["phone"] is None
    assert client.put(f"/api/contacts/{cid}", json={"email": "a@b.com"},
                      headers=auth).status_code == 422
    assert client.delete(f"/api/contacts/{cid}", headers=auth).status_code == 204
    assert client.get(f"/api/contacts/{cid}", headers=auth).status_code == 404


def test_validation_and_duplicates(client, auth):
    r = client.post("/api/contacts", json={"name": "", "email": "bad", "phone": "12"}, headers=auth)
    assert r.status_code == 422 and {"name", "email", "phone"} <= set(r.json["error"]["details"])
    assert client.post("/api/contacts", json={"name": "No Contact Info"},
                       headers=auth).status_code == 422
    assert client.post("/api/contacts", json=contact(), headers=auth).status_code == 201
    # same email, different case
    r = client.post("/api/contacts", json=contact(name="Other", email="ASHA@mail.com", phone=None),
                    headers=auth)
    assert r.status_code == 409 and "existing_contact_id" in r.json["error"]["details"]
    # same phone, different formatting
    r = client.post("/api/contacts", json=contact(name="Other", email="x@mail.com",
                                                  phone="+91 98765 43210"),
                    headers=auth)
    assert r.status_code == 409
    assert client.post("/api/contacts", data="nope", headers=auth).status_code == 400


def test_search_filter_sort_pagination(client, auth):
    rows = [("Zed", "zed@x.com", "9000000001", "Acme", "professional"),
            ("Amy", "amy@y.com", "9000000002", "Beta", "personal"),
            ("Bob", "bob@x.com", "9000000003", "Acme", "professional")]
    for name, mail, ph, co, typ in rows:
        client.post("/api/contacts", json={"name": name, "email": mail, "phone": ph,
                                           "company": co, "contact_type": typ}, headers=auth)
    names = lambda r: [c["name"] for c in r.json["data"]]
    assert names(client.get("/api/contacts", headers=auth)) == ["Amy", "Bob", "Zed"]  # default sort
    assert names(client.get("/api/contacts?q=amy", headers=auth)) == ["Amy"]          # by name
    assert names(client.get("/api/contacts?q=@x.com&sort=name&order=desc", headers=auth)) == ["Zed", "Bob"]
    assert names(client.get("/api/contacts?q=9000000003", headers=auth)) == ["Bob"]   # by phone
    assert len(client.get("/api/contacts?company=acme", headers=auth).json["data"]) == 2
    assert len(client.get("/api/contacts?contact_type=personal", headers=auth).json["data"]) == 1
    r = client.get("/api/contacts?per_page=2&page=2", headers=auth)
    assert len(r.json["data"]) == 1 and r.json["meta"]["pages"] == 2
    assert client.get("/api/contacts?sort=password", headers=auth).status_code == 400
    assert client.get("/api/contacts?page=0", headers=auth).status_code == 400


def test_users_cannot_see_each_others_contacts(client, auth):
    cid = client.post("/api/contacts", json=contact(), headers=auth).json["id"]
    other = register(client, email="other@mail.com")
    assert client.get("/api/contacts", headers=other).json["meta"]["total"] == 0
    assert client.get(f"/api/contacts/{cid}", headers=other).status_code == 404
    assert client.delete(f"/api/contacts/{cid}", headers=other).status_code == 404
    # the other user may save the same email/phone in their own list
    assert client.post("/api/contacts", json=contact(), headers=other).status_code == 201
