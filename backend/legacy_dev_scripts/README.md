Old one-off development scripts (not part of the automated suite).
They predate the course-scoped content model and now fail for reasons unrelated to
the application (they pass plain dicts to functions that take Pydantic models, or expect
seed rows that were removed). The maintained tests are in backend/: test_http.py,
test_project_features.py and test_student_dashboard.py.
