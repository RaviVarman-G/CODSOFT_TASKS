# Student Record Management API

Flask + SQLAlchemy (SQLite) REST API for students, courses and enrollments.

## Run
```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5000  (creates students.db)
pytest                   # run the test suite
```
Set `DATABASE_URL` to use another database (e.g. PostgreSQL).

## Structure
| File | Purpose |
|---|---|
| `app.py` | App factory, blueprint registration |
| `models.py` | Student, Course, Enrollment tables (FKs, unique + check constraints, cascades) |
| `validators.py` | Rule-based input validation (422 with per-field errors) |
| `helpers.py` | JSON parsing, sorting, pagination |
| `errors.py` | Uniform JSON error responses |
| `routes/` | One blueprint per resource |
| `tests/` | pytest suite |

## Endpoints
| Method | Path | Notes |
|---|---|---|
| GET/POST | `/api/students` | list / create |
| GET/PUT/PATCH/DELETE | `/api/students/<id>` | PUT = full replace, PATCH = partial |
| GET | `/api/students/<id>/enrollments` | |
| GET/POST | `/api/courses` | list / create |
| GET/PUT/PATCH/DELETE | `/api/courses/<id>` | |
| GET | `/api/courses/<id>/enrollments` | |
| GET/POST | `/api/enrollments` | create needs `student_id`, `course_id` |
| GET/PUT/PATCH/DELETE | `/api/enrollments/<id>` | only `status`, `grade` editable |
| GET | `/api/health` | |

## Query parameters (list endpoints)
- **Pagination:** `page` (default 1), `per_page` (default 10, max 100)
- **Sorting:** `sort=<field>&order=asc|desc`
- **Students:** `q` (name/email search), `department`
- **Courses:** `q` (code/title search), `credits`, `instructor`
- **Enrollments:** `student_id`, `course_id`, `status` (enrolled/completed/dropped)

List response: `{"data": [...], "meta": {"page", "per_page", "total", "pages"}}`

## Status codes
`200` OK · `201` Created · `204` Deleted · `400` bad JSON/query param · `404` not found ·
`409` duplicate (email, course code, enrollment) · `422` validation failed · `500` server error

Errors: `{"error": {"code": 422, "message": "Validation failed.", "details": {"email": "Must be a valid email address."}}}`

## Examples
```bash
curl -X POST localhost:5000/api/students -H "Content-Type: application/json" \
  -d '{"first_name":"Ravi","last_name":"Varman","email":"ravi@mail.com","department":"IT"}'

curl -X POST localhost:5000/api/courses -H "Content-Type: application/json" \
  -d '{"code":"CS101","title":"Intro to CS","credits":4}'

curl -X POST localhost:5000/api/enrollments -H "Content-Type: application/json" \
  -d '{"student_id":1,"course_id":1}'

curl "localhost:5000/api/students?q=ravi&department=IT&sort=last_name&order=desc&page=1&per_page=5"
```
