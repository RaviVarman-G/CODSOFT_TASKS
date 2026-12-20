# CodSoft Backend Development Internship

Three REST API projects built with Python, Flask, SQLAlchemy and SQLite.

| Task | Project | Highlights |
|---|---|---|
| 1 | [Student Record Management API](Task1_Student_Record_API) | Students, courses and enrollments, validation, search, sorting, pagination |
| 2 | [Contact Management API](Task2_Contact_Management_API) | Secure login, per-user contacts, duplicate prevention, search by name, email or phone |
| 3 | [Task Management API](Task3_Task_Management_API) | Login, task status, priorities, due dates, filters, Swagger and Postman docs |

## How to run any task
```bash
cd Task1_Student_Record_API    # or Task2_... / Task3_...
pip install -r requirements.txt
python app.py
pytest
```
Task 1 runs on port 5000, Task 2 on port 5001 and Task 3 on port 5002. Each folder has its own README with all endpoints.
