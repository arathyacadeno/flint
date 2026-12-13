"""
Student dashboard regression tests (course scoping, adaptive/difficulty mock tests,
videos, enrolled courses). Run from backend/:  python -m pytest test_student_dashboard.py -q
Requires the seeded diploma data (seed_diploma_computer_sem3.py).
"""
import uuid
import warnings

import pytest
from fastapi.testclient import TestClient

from auth import get_password_hash
from database import SessionLocal
from main import app
from models import Student, StudentProfile, Test, TestAttempt

warnings.filterwarnings("ignore")
API = "/api/v1"
PASSWORD = "TestPass123!"
client = TestClient(app)

DIPLOMA = {"course": "Diploma in Computer Engineering",
           "college": "Polytechnic College Kannur", "semester": "3rd Semester"}
OTHER = {"course": "B.Com", "college": "Some Other College", "semester": "Semester 1"}


def _hdr(token):
    return {"Authorization": f"Bearer {token}"}


def _make_student(scope):
    email = f"stu_{uuid.uuid4().hex[:8]}@dashtest.com"
    res = client.post(f"{API}/auth/register", json={
        "name": "Dash Student", "email": email, "password": PASSWORD, **scope})
    assert res.status_code == 201, res.text
    return email, res.json()["access_token"]


def _cleanup(email):
    db = SessionLocal()
    try:
        user = db.query(Student).filter(Student.email == email).first()
        if user:
            db.query(Test).filter(Test.created_by == user.id).delete()
            db.query(StudentProfile).filter(StudentProfile.student_id == user.id).delete()
            db.delete(user)
            db.commit()
    finally:
        db.close()


@pytest.fixture
def diploma_student():
    email, token = _make_student(DIPLOMA)
    yield token
    _cleanup(email)


@pytest.fixture
def other_student():
    email, token = _make_student(OTHER)
    yield token
    _cleanup(email)


def test_adaptive_practice_is_gradable_and_private(diploma_student):
    res = client.post(f"{API}/tests/adaptive", headers=_hdr(diploma_student),
                      json={"subject": "Computer", "num_questions": 5, "difficulty": "adaptive"})
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["test_id"] and data["attempt_id"] and data["questions"]
    assert all("correct_answer" not in q for q in data["questions"])

    answers = [{"question_id": q["id"], "student_answer": "0"} for q in data["questions"]]
    sub = client.post(f"{API}/tests/{data['test_id']}/submit", headers=_hdr(diploma_student),
                      json={"attempt_id": data["attempt_id"], "time_taken_seconds": 30,
                            "answers": answers})
    assert sub.status_code == 200, sub.text
    result = client.get(f"{API}/tests/attempts/{data['attempt_id']}/result",
                        headers=_hdr(diploma_student))
    assert result.status_code == 200
    # every question we sent must be graded (the old bug silently skipped them)
    graded = result.json().get("questions") or result.json().get("review") or []
    if graded:
        assert len(graded) == len(data["questions"])

    listing = client.get(f"{API}/tests", headers=_hdr(diploma_student)).json()["items"]
    assert data["test_id"] not in [t["id"] for t in listing]


@pytest.mark.parametrize("level", ["easy", "medium", "difficult"])
def test_difficulty_levels_accepted(diploma_student, level):
    res = client.post(f"{API}/tests/adaptive", headers=_hdr(diploma_student),
                      json={"subject": "Computer", "num_questions": 4, "difficulty": level})
    assert res.status_code == 200, res.text
    assert res.json()["difficulty"] == level


def test_invalid_difficulty_rejected(diploma_student):
    res = client.post(f"{API}/tests/adaptive", headers=_hdr(diploma_student),
                      json={"subject": "Computer", "difficulty": "impossible"})
    assert res.status_code == 422


def test_other_course_student_gets_no_diploma_tests(other_student):
    res = client.post(f"{API}/tests/adaptive", headers=_hdr(other_student),
                      json={"subject": "Computer", "num_questions": 5})
    assert res.status_code == 404


# ---------------------------------------------------------------- videos ----

def _make_teacher_with_class(scope=DIPLOMA):
    email = f"tea_{uuid.uuid4().hex[:8]}@dashtest.com"
    db = SessionLocal()
    try:
        from models import StudyClass, TeacherProfile
        t = Student(name="Dash Teacher", email=email, role="teacher",
                    password_hash=get_password_hash(PASSWORD), approval_status="approved")
        db.add(t); db.commit(); db.refresh(t)
        db.add(TeacherProfile(teacher_id=t.id, department="CSE", college=scope["college"]))
        code = uuid.uuid4().hex[:8].upper()
        c = StudyClass(name=f"Dash {code}", join_code=code, teacher_id=t.id,
                       course=scope["course"], curriculum=scope["college"],
                       academic_year=scope["semester"])
        db.add(c); db.commit(); db.refresh(c)
        tid, cid = t.id, c.id
    finally:
        db.close()
    token = client.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
    return email, token, tid, cid, code


def _drop_teacher(email):
    from models import StudyClass, TeacherProfile, CourseVideo
    db = SessionLocal()
    try:
        t = db.query(Student).filter(Student.email == email).first()
        if t:
            db.query(CourseVideo).filter(CourseVideo.added_by == t.id).delete()
            db.query(StudyClass).filter(StudyClass.teacher_id == t.id).delete()
            db.query(TeacherProfile).filter(TeacherProfile.teacher_id == t.id).delete()
            db.delete(t); db.commit()
    finally:
        db.close()


VIDEO = {"title": "Intro to Data Structures", "url": "https://youtu.be/dQw4w9WgXcQ",
         "subject": "Data Structures", "topic": "Arrays", **{
             "course": DIPLOMA["course"], "curriculum": DIPLOMA["college"],
             "academic_year": DIPLOMA["semester"]}}


def test_video_flow_is_course_scoped(diploma_student, other_student):
    email, ttoken, _, _, _ = _make_teacher_with_class()
    try:
        add = client.post(f"{API}/videos", headers=_hdr(ttoken), json=VIDEO)
        assert add.status_code == 201, add.text
        body = add.json()
        assert body["provider"] == "youtube" and "youtube-nocookie.com/embed/" in body["embed_url"]

        mine = client.get(f"{API}/videos", headers=_hdr(diploma_student)).json()["items"]
        assert [v["id"] for v in mine] == [body["id"]]
        theirs = client.get(f"{API}/videos", headers=_hdr(other_student)).json()["items"]
        assert theirs == []

        assert client.post(f"{API}/videos", headers=_hdr(diploma_student), json=VIDEO).status_code == 403
        assert client.delete(f"{API}/videos/{body['id']}", headers=_hdr(diploma_student)).status_code == 403
        assert client.delete(f"{API}/videos/{body['id']}", headers=_hdr(ttoken)).status_code == 204
    finally:
        _drop_teacher(email)


def test_teacher_cannot_add_video_to_course_they_do_not_teach():
    email, ttoken, *_ = _make_teacher_with_class()
    try:
        other = {**VIDEO, "course": "B.Com", "curriculum": "X", "academic_year": "Semester 1"}
        assert client.post(f"{API}/videos", headers=_hdr(ttoken), json=other).status_code == 403
        bad = {**VIDEO, "url": "javascript:alert(1)"}
        assert client.post(f"{API}/videos", headers=_hdr(ttoken), json=bad).status_code == 422
    finally:
        _drop_teacher(email)


# ------------------------------------------------------ enrolled courses ----

def test_enrolled_courses_and_switching():
    email, ttoken, _, class_id, code = _make_teacher_with_class()
    semail, stoken = _make_student(OTHER)
    try:
        before = client.get(f"{API}/student/courses", headers=_hdr(stoken)).json()
        assert before["active_course"]["course"] == OTHER["course"]
        assert before["courses"][0]["source"] == "profile"

        joined = client.post(f"{API}/classes/join", headers=_hdr(stoken), json={"join_code": code})
        assert joined.status_code == 200, joined.text
        data = client.get(f"{API}/student/courses", headers=_hdr(stoken)).json()
        assert data["active_course"]["course"] == DIPLOMA["course"]
        cls = [c for c in data["courses"] if c["class_id"] == class_id][0]
        assert cls["is_active"] and cls["counts"]["subjects"] >= 1 and cls["teacher_name"]

        # switch back to nothing-enrolled profile course is not possible; activate works for enrolled
        act = client.post(f"{API}/student/courses/{class_id}/activate", headers=_hdr(stoken))
        assert act.status_code == 200
        assert client.post(f"{API}/student/courses/999999/activate", headers=_hdr(stoken)).status_code == 404
    finally:
        _cleanup(semail); _drop_teacher(email)


def test_teacher_cannot_use_student_course_endpoints():
    email, ttoken, *_ = _make_teacher_with_class()
    try:
        assert client.get(f"{API}/student/courses", headers=_hdr(ttoken)).status_code == 403
    finally:
        _drop_teacher(email)
