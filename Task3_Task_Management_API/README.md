# Task Management API

Flask + SQLAlchemy (SQLite) REST API for managing personal tasks. Includes the bonus
features: due dates, priority levels, categories and user authentication.

## Run
```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5002  (creates tasks.db)
pytest                   # run the test suite (9 tests)
```
Environment variables: `SECRET_KEY` (token signing key, change in production), `DATABASE_URL`.

## API documentation
- **Swagger UI:** start the server and open http://127.0.0.1:5002/docs
  (click **Authorize** and paste the token from register/login to try the endpoints).
  The page loads Swagger from a CDN, so it needs an internet connection.
- **OpenAPI spec:** `docs/openapi.json` (also served at `/api/openapi.json`)
- **Postman:** import `docs/postman_collection.json`. Run **Register** (or **Login**) first;
  it saves the token automatically, then every other request works.

## Structure (routes -> controllers -> models)
| Folder / file | Purpose |
|---|---|
| `app.py` | App factory, blueprint registration |
| `routes/` | Thin HTTP layer: reads the request, calls a controller, returns the response |
| `controllers/` | Business logic: filtering, sorting, status changes, ownership checks |
| `models/` | Database tables: `User`, `Task` (with DB-level check constraints) |
| `validators.py` | Rule-based input validation (422 with per-field errors) |
| `auth.py` | Signed, expiring login tokens and `@login_required` |
| `errors.py`, `helpers.py` | Uniform JSON errors, pagination helpers |
| `docs/` | Swagger (OpenAPI) spec and Postman collection |
| `tests/` | pytest suite |

## Endpoints
| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/register` | name, email, password (8+ chars, letter + digit) |
| POST | `/api/auth/login` | returns a token |
| GET | `/api/auth/me` | current user |
| GET | `/api/tasks` | list with search, filters, sorting, pagination |
| POST | `/api/tasks` | add a task (`title` required) |
| GET | `/api/tasks/<id>` | one task |
| PUT | `/api/tasks/<id>` | full replace (omitted optional fields reset) |
| PATCH | `/api/tasks/<id>` | partial update |
| PATCH | `/api/tasks/<id>/complete` | mark completed |
| PATCH | `/api/tasks/<id>/pending` | mark pending |
| DELETE | `/api/tasks/<id>` | delete |

All `/api/tasks` routes need the header `Authorization: Bearer <token>`.

## Task fields
`title` (required, max 150), `description`, `status` (`pending` or `completed`, default pending),
`priority` (`low`, `medium`, `high`, default medium), `category`, `due_date` (`YYYY-MM-DD`).
Responses also include `is_overdue` and `completed_at` (set automatically when a task is completed).

## Query parameters (GET /api/tasks)
- **Search:** `q` (title and description)
- **Filter:** `status`, `priority`, `category`, `due_before`, `due_after`, `overdue=true|false`
- **Sort:** `sort=id|title|due_date|priority|status|created_at`, `order=asc|desc`
  (default: newest first; priority sorts low < medium < high; tasks without a due date come last)
- **Pagination:** `page` (default 1), `per_page` (default 10, max 100)

List response: `{"data": [...], "meta": {"page", "per_page", "total", "pages"}}`

## Status codes
`200` OK · `201` Created · `204` Deleted · `400` bad JSON or query parameter · `401` missing/invalid/expired token or wrong login ·
`404` not found (also for other users' tasks) · `409` duplicate account · `422` validation failed · `500` server error

Errors: `{"error": {"code": 422, "message": "Validation failed.", "details": {"title": "..."}}}`

## Example (PowerShell)
```powershell
$h = @{"Content-Type"="application/json"}
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5002/api/auth/register -Headers $h -Body '{"name":"Ravi","email":"ravi@mail.com","password":"secret123"}'
$auth = @{"Content-Type"="application/json"; "Authorization"="Bearer $($r.token)"}
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5002/api/tasks -Headers $auth -Body '{"title":"Finish Task 3","priority":"high","due_date":"2026-12-31"}'
Invoke-RestMethod -Method Patch -Uri http://127.0.0.1:5002/api/tasks/1/complete -Headers $auth
(Invoke-RestMethod -Uri "http://127.0.0.1:5002/api/tasks?status=completed" -Headers $auth).data
```

## Silent demo
With the server running: `powershell -ExecutionPolicy Bypass -File .\demo.ps1`
