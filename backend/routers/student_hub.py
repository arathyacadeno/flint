"""
Student hub: enrolled courses and teacher-curated course videos.

* GET  /student/courses                    - every course the student is enrolled in,
                                             with live counts of the content in it
* POST /student/courses/{class_id}/activate - make an enrolled class the active course
                                             (all dashboards are scoped to it)
* GET/POST/DELETE /videos                  - course videos, scoped to the student's course
"""
import re
from typing import Optional
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from academic_scope import normalize_academic_year
from auth import get_current_user, require_student_role, require_teacher
from database import get_db
from models import (
    ClassEnrollment, CourseSummary, CourseVideo, QuestionPaper, SkillProfile, Student,
    StudentProfile, StudyClass, StudyMaterial, Subject, Test, Topic,
)

router = APIRouter()


def _norm(value: Optional[str]) -> str:
    return " ".join((value or "").casefold().split())


def scope_matches(row_course, row_curriculum, row_year, course, curriculum, year) -> bool:
    """A content row belongs to a course scope when its course is equal and its
    institution / semester are either unset (applies to everyone in the course) or equal."""
    if not _norm(course) or _norm(row_course) != _norm(course):
        return False
    if _norm(row_curriculum) and _norm(curriculum) and _norm(row_curriculum) != _norm(curriculum):
        return False
    if _norm(row_year) and year and normalize_academic_year(row_year) != year:
        return False
    return True


def _profile_scope(db: Session, user: Student):
    profile = db.query(StudentProfile).filter(StudentProfile.student_id == user.id).first()
    if not profile or not (profile.course or "").strip():
        return None
    return (
        profile.course.strip(),
        (profile.college or "").strip(),
        normalize_academic_year(profile.semester),
        (profile.semester or "").strip(),
    )


# ---------------------------------------------------------------- videos ----

_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def parse_video_url(url: str) -> dict:
    """Validate a video link; return provider and an embeddable url when possible."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(status_code=422, detail="Enter a valid http(s) video link.")
    host = parsed.netloc.lower().removeprefix("www.").removeprefix("m.")
    video_id = None
    if host == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if parsed.path == "/watch":
            video_id = (parse_qs(parsed.query).get("v") or [None])[0]
        else:
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in ("embed", "shorts", "live"):
                video_id = parts[1]
    if video_id and _YT_ID.match(video_id):
        return {
            "provider": "youtube",
            "video_id": video_id,
            "embed_url": f"https://www.youtube-nocookie.com/embed/{video_id}",
            "watch_url": f"https://www.youtube.com/watch?v={video_id}",
        }
    return {"provider": "link", "video_id": None, "embed_url": None, "watch_url": url.strip()}


def _video_dict(video: CourseVideo) -> dict:
    info = parse_video_url(video.url)
    return {
        "id": video.id,
        "title": video.title,
        "description": video.description,
        "subject": video.subject,
        "topic": video.topic,
        "course": video.course,
        "curriculum": video.curriculum,
        "academic_year": video.academic_year,
        "duration_minutes": video.duration_minutes,
        "added_by": video.added_by,
        "added_by_name": video.uploader.name if video.uploader else None,
        "created_at": video.created_at,
        **info,
    }


class VideoCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    url: str = Field(..., min_length=8, max_length=500)
    subject: str = Field(..., min_length=1, max_length=100)
    topic: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=2000)
    course: str = Field(..., min_length=1, max_length=100)
    curriculum: Optional[str] = Field(None, max_length=150)
    academic_year: Optional[str] = Field(None, max_length=20)
    duration_minutes: Optional[int] = Field(None, ge=1, le=1000)


@router.get("/videos")
def list_videos(
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    q: Optional[str] = Query(None, max_length=100),
    current_user: Student = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    videos = db.query(CourseVideo).order_by(CourseVideo.created_at.desc()).all()
    if current_user.role == "student":
        scope = _profile_scope(db, current_user)
        if scope is None:
            return {"scope": None, "subjects": [], "items": []}
        course, curriculum, year, _ = scope
        videos = [v for v in videos if scope_matches(v.course, v.curriculum, v.academic_year,
                                                      course, curriculum, year)]
    elif current_user.role == "teacher":
        class_scopes = db.query(StudyClass).filter(StudyClass.teacher_id == current_user.id).all()
        videos = [v for v in videos if v.added_by == current_user.id or any(
            scope_matches(v.course, v.curriculum, v.academic_year, c.course, c.curriculum,
                          normalize_academic_year(c.academic_year)) for c in class_scopes)]

    subjects = sorted({v.subject for v in videos})
    if subject:
        videos = [v for v in videos if _norm(v.subject) == _norm(subject)]
    if topic:
        videos = [v for v in videos if _norm(v.topic) == _norm(topic)]
    if q and q.strip():
        term = q.strip().casefold()
        videos = [v for v in videos if term in " ".join(
            [v.title or "", v.subject or "", v.topic or "", v.description or ""]).casefold()]
    return {
        "scope": None,
        "subjects": subjects,
        "items": [_video_dict(v) for v in videos],
    }


@router.post("/videos", status_code=status.HTTP_201_CREATED)
def add_video(
    payload: VideoCreate,
    current_user: Student = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    parse_video_url(payload.url)  # validates
    if current_user.role == "teacher":
        owns_scope = db.query(StudyClass).filter(
            StudyClass.teacher_id == current_user.id,
        ).all()
        if not any(
            scope_matches(payload.course, payload.curriculum, payload.academic_year,
                          c.course, c.curriculum, normalize_academic_year(c.academic_year))
            for c in owns_scope
        ):
            raise HTTPException(
                status_code=403,
                detail="You can only add videos to a course you teach (create a class first).",
            )
    video = CourseVideo(
        title=payload.title.strip(), url=payload.url.strip(),
        description=(payload.description or "").strip() or None,
        subject=payload.subject.strip(),
        topic=(payload.topic or "").strip() or None,
        course=payload.course.strip(),
        curriculum=(payload.curriculum or "").strip() or None,
        academic_year=(payload.academic_year or "").strip() or None,
        duration_minutes=payload.duration_minutes,
        added_by=current_user.id,
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    return _video_dict(video)


@router.delete("/videos/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_video(
    video_id: int,
    current_user: Student = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    video = db.query(CourseVideo).filter(CourseVideo.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    if current_user.role != "admin" and video.added_by != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete videos you added.")
    db.delete(video)
    db.commit()


# ------------------------------------------------------- enrolled courses ----

def _course_entry(db: Session, course, curriculum, semester_label, year_key, skills):
    def m(row):
        return scope_matches(row.course, row.curriculum, row.academic_year,
                             course, curriculum, year_key)

    subjects = [s for s in db.query(Subject).all() if m(s)]
    subject_ids = [s.id for s in subjects]
    topics = db.query(Topic).filter(Topic.subject_id.in_(subject_ids)).all() if subject_ids else []
    materials = [x for x in db.query(StudyMaterial).all() if m(x)]
    summaries = [x for x in db.query(CourseSummary).all() if m(x)]
    videos = [x for x in db.query(CourseVideo).all() if m(x)]
    papers = [x for x in db.query(QuestionPaper).filter(
        QuestionPaper.approval_status == "approved").all() if m(x)]
    tests = [x for x in db.query(Test).filter(
        Test.is_published.is_(True), Test.approval_status == "approved",
        Test.is_adaptive.isnot(True)).all() if m(x)]

    subject_names = {_norm(s.name) for s in subjects}
    scoped_skills = [s for s in skills if _norm(s.subject) in subject_names]
    return {
        "course": course,
        "curriculum": curriculum or None,
        "academic_year": semester_label or None,
        "subjects": [{"id": s.id, "name": s.name, "code": s.code} for s in
                     sorted(subjects, key=lambda s: s.name.casefold())],
        "counts": {
            "subjects": len(subjects),
            "topics": len(topics),
            "materials": len(materials),
            "summaries": len(summaries),
            "videos": len(videos),
            "papers": len(papers),
            "mock_tests": len(tests),
        },
        "skills": {
            "weak": sum(1 for s in scoped_skills if s.status == "weak"),
            "average": sum(1 for s in scoped_skills if s.status == "average"),
            "strong": sum(1 for s in scoped_skills if s.status == "strong"),
        },
    }


@router.get("/student/courses")
def my_enrolled_courses(
    current_user: Student = Depends(require_student_role),
    db: Session = Depends(get_db),
):
    scope = _profile_scope(db, current_user)
    skills = db.query(SkillProfile).filter(SkillProfile.student_id == current_user.id).all()

    enrollments = db.query(ClassEnrollment).filter(
        ClassEnrollment.student_id == current_user.id).all()
    entries, seen_keys = [], set()
    for enrollment in sorted(enrollments, key=lambda e: e.joined_at or 0):
        cls = enrollment.study_class
        if cls is None or not cls.is_active:
            continue
        year_key = normalize_academic_year(cls.academic_year)
        entry = _course_entry(db, cls.course, cls.curriculum, cls.academic_year, year_key, skills)
        entry.update({
            "class_id": cls.id,
            "class_name": cls.name,
            "teacher_name": cls.teacher.name if cls.teacher else None,
            "joined_at": enrollment.joined_at,
            "source": "class",
            "is_active": bool(scope) and scope[0].casefold() == _norm(cls.course)
            and _norm(scope[1]) == _norm(cls.curriculum) and scope[2] == year_key,
        })
        entries.append(entry)
        seen_keys.add((_norm(cls.course), _norm(cls.curriculum), year_key))

    if scope and (_norm(scope[0]), _norm(scope[1]), scope[2]) not in seen_keys:
        entry = _course_entry(db, scope[0], scope[1], scope[3], scope[2], skills)
        entry.update({"class_id": None, "class_name": None, "teacher_name": None,
                      "joined_at": None, "source": "profile", "is_active": True})
        entries.insert(0, entry)

    return {
        "active_course": ({"course": scope[0], "curriculum": scope[1] or None,
                           "academic_year": scope[3] or None} if scope else None),
        "courses": entries,
    }


@router.post("/student/courses/{class_id}/activate")
def activate_course(
    class_id: int,
    current_user: Student = Depends(require_student_role),
    db: Session = Depends(get_db),
):
    enrollment = db.query(ClassEnrollment).filter(
        ClassEnrollment.class_id == class_id,
        ClassEnrollment.student_id == current_user.id,
    ).first()
    if not enrollment or not enrollment.study_class or not enrollment.study_class.is_active:
        raise HTTPException(status_code=404, detail="You are not enrolled in that class.")
    cls = enrollment.study_class
    profile = db.query(StudentProfile).filter(StudentProfile.student_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(student_id=current_user.id)
        db.add(profile)
    profile.course = cls.course
    profile.college = cls.curriculum
    profile.semester = cls.academic_year
    db.commit()
    return {"message": f"{cls.course} is now your active course.",
            "course": cls.course, "curriculum": cls.curriculum,
            "academic_year": cls.academic_year}
