# Contact Management API

Flask + SQLAlchemy (SQLite) REST API to securely manage personal and professional
contacts. Users register and log in; each user can only access their own contacts.

## Run
```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5001  (creates contacts.db)
pytest                   # run the test suite
```
Environment variables: `SECRET_KEY` (token signing key, change in production), `DATABASE_URL`.

## Structure
| File | Purpose |
|---|---|
| `app.py` | App factory, blueprint registration |
| `models.py` | `User` and `Contact` tables (unique email/phone per user) |
| `auth.py` | Signed, expiring login tokens and `@login_required` |
| `validators.py` | Rule-based input validation (422 with per-field errors) |
| `helpers.py` | JSON parsing, sorting, pagination |
| `errors.py` | Uniform JSON error responses |
| `routes/auth.py`, `routes/contacts.py` | Endpoints |
| `tests/` | pytest suite |

## Endpoints
| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/register` | name, email, password (8+ chars, letter + digit) |
| POST | `/api/auth/login` | returns a token |
| GET | `/api/auth/me` | current user |
| GET/POST | `/api/contacts` | list / create (needs `name` and an email or phone) |
| GET/PUT/PATCH/DELETE | `/api/contacts/<id>` | PUT = full replace, PATCH = partial |

All `/api/contacts` routes need the header `Authorization: Bearer <token>`.

## Contact fields
`name` (required), `email`, `phone`, `address`, `company`, `job_title`,
`contact_type` (`personal` or `professional`). At least one of email/phone is required.
Phones are stored as digits only (`+91 98765-43210` -> `+919876543210`); emails are lower-cased.

## Query parameters (GET /api/contacts)
- **Search:** `q` matches name, email or phone
- **Filter:** `company`, `contact_type`
- **Sort:** `sort=name|email|company|created_at|id`, `order=asc|desc`
- **Pagination:** `page` (default 1), `per_page` (default 10, max 100)

List response: `{"data": [...], "meta": {"page", "per_page", "total", "pages"}}`

## Status codes
`200` OK · `201` Created · `204` Deleted · `400` bad JSON/query param · `401` missing/invalid/expired token or wrong login ·
`404` not found (also for other users' contacts) · `409` duplicate · `422` validation failed · `500` server error

Errors: `{"error": {"code": 409, "message": "...", "details": {...}}}`

## Duplicate prevention
A user cannot save two contacts with the same email or the same phone number
(checked after normalising case and phone formatting, and enforced by database
unique constraints). The 409 response includes `existing_contact_id`.

## Example (PowerShell)
```powershell
$h = @{"Content-Type"="application/json"}
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5001/api/auth/register -Headers $h -Body '{"name":"Ravi","email":"ravi@mail.com","password":"secret123"}'
$auth = @{"Content-Type"="application/json"; "Authorization"="Bearer $($r.token)"}
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5001/api/contacts -Headers $auth -Body '{"name":"Asha Kumar","email":"asha@mail.com","phone":"+91 98765 43210","company":"Infosys"}'
Invoke-RestMethod -Uri "http://127.0.0.1:5001/api/contacts?q=asha&sort=name" -Headers $auth
```
