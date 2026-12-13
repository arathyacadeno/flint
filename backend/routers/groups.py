import datetime
import secrets
from typing import List, Dict, Optional, Any, Literal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session
from sqlalchemy import func, inspect as sa_inspect, or_, text

from database import get_db
from models import (
    StudyGroup,
    GroupMember,
    TeachingPair,
    StudySchedule,
    Student,
    StudentProfile,
    SkillProfile,
    Topic,
    StudyClass,
    ClassEnrollment,
    QuizAttempt,
)
from auth import get_current_user, require_teacher, require_student
from ml.group_matcher import (
    form_balanced_study_groups,
    generate_peer_teaching_recommendations,
    match_study_schedules,
)

router = APIRouter()


# ─────────────────────────────────────────────
# PYDANTIC SCHEMAS
# ─────────────────────────────────────────────

class ScheduleSlotCreate(BaseModel):
    day_of_week: str = Field(..., min_length=3, max_length=20, example="Monday")
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", example="17:00")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", example="19:00")
    study_mode: Literal["online", "offline", "either"] = "online"

    @model_validator(mode="after")
    def validate_time_range(self):
        try:
            start = datetime.datetime.strptime(self.start_time, "%H:%M").time()
            end = datetime.datetime.strptime(self.end_time, "%H:%M").time()
        except ValueError as exc:
            raise ValueError("Times must be valid 24-hour HH:MM values.") from exc
        if end <= start:
            raise ValueError("end_time must be later than start_time.")
        return self


class ScheduleSlotOut(BaseModel):
    id: int
    day_of_week: str
    start_time: str
    end_time: str
    study_mode: str
    is_available: bool

    class Config:
        from_attributes = True


class PeerTeachingItem(BaseModel):
    id: Optional[int] = None
    tutor_id: int
    tutor_name: str
    learner_id: int
    learner_name: str
    topic_name: str
    reason: str
    status: Optional[str] = "recommended"


class GroupMemberSummary(BaseModel):
    student_id: int
    name: str
    role: str
    strong_topics: List[str]
    weak_topics: List[str]


class StudyGroupDetailOut(BaseModel):
    id: int
    name: str
    join_code: Optional[str] = None
    class_id: Optional[int] = None
    status: str
    member_count: int
    coverage_rate: float
    covered_topics: List[str]
    uncovered_topics: List[str]
    members: List[GroupMemberSummary]
    teaching_pairs: List[PeerTeachingItem]
    common_schedules: List[Dict[str, Any]] = []
    progress_summary: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime.datetime


class StudyGroupCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    class_id: Optional[int] = None


class GroupJoinRequest(BaseModel):
    join_code: str = Field(..., min_length=4, max_length=16)


class GenerateGroupsRequest(BaseModel):
    class_id: Optional[int] = None
    min_size: int = Field(3, ge=3, le=5)
    max_size: int = Field(5, ge=3, le=5)
    reset_existing: bool = True

    @model_validator(mode="after")
    def validate_group_size_range(self):
        if self.min_size > self.max_size:
            raise ValueError("min_size must not exceed max_size.")
        return self


class GroupReviewRequest(BaseModel):
    decision: Literal["approve", "reject"]


_GROUP_SCHEMA_VERIFIED = False


def _ensure_group_join_code_schema(db: Session) -> None:
    """Ensure study_groups.join_code exists even if migrations were not run yet."""
    global _GROUP_SCHEMA_VERIFIED
    if _GROUP_SCHEMA_VERIFIED:
        return
    try:
        bind = db.get_bind()
        if getattr(bind, "dialect", None) is None:
            return
        columns = {col["name"] for col in sa_inspect(bind).get_columns("study_groups")}
        if "join_code" not in columns:
            if bind.dialect.name == "postgresql":
                db.execute(text("ALTER TABLE study_groups ADD COLUMN IF NOT EXISTS join_code VARCHAR(16)"))
                db.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_study_group_join_code ON study_groups (join_code)"
                ))
            else:
                db.execute(text("ALTER TABLE study_groups ADD COLUMN join_code VARCHAR(16)"))
            db.commit()
        _GROUP_SCHEMA_VERIFIED = True
    except Exception:
        db.rollback()


def _generate_group_join_code(db: Session) -> str:
    code = secrets.token_hex(4).upper()
    while db.query(StudyGroup.id).filter(StudyGroup.join_code == code).first():
        code = secrets.token_hex(4).upper()
    return code


def _sync_group_teaching_pairs(db: Session, group: StudyGroup) -> None:
    """Add any newly uncovered peer-teaching pairings after group membership changes."""
    member_payloads = []
    for gm in group.members:
        student = gm.student
        if not student:
            continue
        skills = db.query(SkillProfile).filter(SkillProfile.student_id == student.id).all()
        member_payloads.append({
            "id": student.id,
            "name": student.name,
            "weak_topics": [sp.topic for sp in skills if sp.status == "weak"],
            "strong_topics": [sp.topic for sp in skills if sp.status == "strong"],
            "mastery_scores": {sp.topic: sp.mastery_score for sp in skills},
        })

    if len(member_payloads) < 2:
        return

    existing_keys = {
        (tp.tutor_id, tp.learner_id, tp.topic_id)
        for tp in group.teaching_pairs
    }
    for pair in generate_peer_teaching_recommendations(member_payloads):
        topic_record = db.query(Topic).filter(Topic.name == pair["topic_name"]).first()
        topic_id = topic_record.id if topic_record else None
        key = (pair["tutor_id"], pair["learner_id"], topic_id)
        if key in existing_keys:
            continue
        existing_keys.add(key)
        db.add(TeachingPair(
            group_id=group.id,
            tutor_id=pair["tutor_id"],
            learner_id=pair["learner_id"],
            topic_id=topic_id,
            reason=pair["reason"],
            status="recommended",
        ))
    db.commit()


def _build_group_detail(db: Session, group: StudyGroup) -> StudyGroupDetailOut:
    if not group.join_code:
        group.join_code = _generate_group_join_code(db)
        db.commit()
        db.refresh(group)

    members_summary: List[GroupMemberSummary] = []
    member_ids: List[int] = []
    member_names: Dict[int, str] = {}

    for gm in group.members:
        s = gm.student
        if not s:
            continue
        member_ids.append(s.id)
        member_names[s.id] = s.name
        skills = db.query(SkillProfile).filter(SkillProfile.student_id == s.id).all()
        members_summary.append(GroupMemberSummary(
            student_id=s.id,
            name=s.name,
            role=gm.role,
            strong_topics=[sp.topic for sp in skills if sp.status == "strong"],
            weak_topics=[sp.topic for sp in skills if sp.status == "weak"],
        ))

    all_weak = set()
    all_strong = set()
    for m in members_summary:
        all_weak.update(m.weak_topics)
        all_strong.update(m.strong_topics)
    covered = sorted(list(all_weak.intersection(all_strong)))
    uncovered = sorted(list(all_weak - set(covered)))
    cov_rate = (len(covered) / max(len(all_weak), 1)) * 100.0 if all_weak else 100.0

    teaching_pairs_out: List[PeerTeachingItem] = []
    for tp in group.teaching_pairs:
        teaching_pairs_out.append(PeerTeachingItem(
            id=tp.id,
            tutor_id=tp.tutor_id,
            tutor_name=tp.tutor.name if tp.tutor else "Tutor",
            learner_id=tp.learner_id,
            learner_name=tp.learner.name if tp.learner else "Learner",
            topic_name=tp.topic.name if tp.topic else "General",
            reason=tp.reason or "",
            status=tp.status or "recommended",
        ))

    schedules_by_member: Dict[int, List[Dict[str, Any]]] = {}
    for sid in member_ids:
        sched_slots = db.query(StudySchedule).filter(
            StudySchedule.student_id == sid,
            StudySchedule.is_available == True
        ).all()
        schedules_by_member[sid] = [
            {
                "day_of_week": sl.day_of_week,
                "start_time": sl.start_time,
                "end_time": sl.end_time,
                "study_mode": sl.study_mode,
            }
            for sl in sched_slots
        ]
    common_times = match_study_schedules(schedules_by_member, member_names)

    return StudyGroupDetailOut(
        id=group.id,
        name=group.name,
        join_code=group.join_code,
        class_id=group.class_id,
        status=group.status,
        member_count=len(members_summary),
        coverage_rate=round(cov_rate, 2),
        covered_topics=covered,
        uncovered_topics=uncovered,
        members=members_summary,
        teaching_pairs=teaching_pairs_out,
        common_schedules=common_times[:4],
        progress_summary=_group_progress_summary(db, group, member_ids),
        created_at=group.created_at,
    )


def _group_progress_summary(db: Session, group: StudyGroup, member_ids: List[int]) -> Dict[str, Any]:
    if not member_ids or not group.created_at:
        return {
            "baseline_accuracy": None,
            "follow_up_accuracy": None,
            "change_points": None,
            "compared_topic_count": 0,
            "follow_up_quiz_count": 0,
        }

    attempts = db.query(
        QuizAttempt.student_id,
        QuizAttempt.topic_id,
        QuizAttempt.accuracy,
        QuizAttempt.created_at,
    ).filter(
        QuizAttempt.student_id.in_(member_ids),
    ).order_by(QuizAttempt.created_at.asc()).all()

    before: Dict[tuple, float] = {}
    after: Dict[tuple, float] = {}
    follow_up_quiz_count = 0
    for student_id, topic_id, accuracy, created_at in attempts:
        key = (student_id, topic_id)
        if created_at < group.created_at:
            before[key] = accuracy
        else:
            after[key] = accuracy
            follow_up_quiz_count += 1

    compared_keys = before.keys() & after.keys()
    if not compared_keys:
        return {
            "baseline_accuracy": None,
            "follow_up_accuracy": None,
            "change_points": None,
            "compared_topic_count": 0,
            "follow_up_quiz_count": follow_up_quiz_count,
        }

    baseline = sum(before[key] for key in compared_keys) / len(compared_keys)
    follow_up = sum(after[key] for key in compared_keys) / len(compared_keys)
    return {
        "baseline_accuracy": round(baseline, 1),
        "follow_up_accuracy": round(follow_up, 1),
        "change_points": round(follow_up - baseline, 1),
        "compared_topic_count": len(compared_keys),
        "follow_up_quiz_count": follow_up_quiz_count,
    }


# ─────────────────────────────────────────────
# STUDY SCHEDULE MANAGEMENT
# ─────────────────────────────────────────────

@router.get("/schedules/my", response_model=List[ScheduleSlotOut])
def get_my_study_schedules(
    current_user: Student = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get current student's weekly study availability slots.
    """
    slots = (
        db.query(StudySchedule)
        .filter(StudySchedule.student_id == current_user.id, StudySchedule.is_available == True)
        .order_by(StudySchedule.day_of_week, StudySchedule.start_time)
        .all()
    )
    return slots


@router.post("/schedules", response_model=ScheduleSlotOut, status_code=status.HTTP_201_CREATED)
def add_study_schedule_slot(
    req: ScheduleSlotCreate,
    current_user: Student = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Add a weekly available study time slot.
    """
    existing = db.query(StudySchedule).filter(
        StudySchedule.student_id == current_user.id,
        StudySchedule.day_of_week == req.day_of_week,
        StudySchedule.start_time == req.start_time,
        StudySchedule.study_mode == req.study_mode,
    ).first()
    if existing:
        existing.end_time = req.end_time
        existing.is_available = True
        db.commit()
        db.refresh(existing)
        return existing

    slot = StudySchedule(
        student_id=current_user.id,
        day_of_week=req.day_of_week,
        start_time=req.start_time,
        end_time=req.end_time,
        study_mode=req.study_mode,
        is_available=True,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.delete("/schedules/{schedule_id}")
def delete_study_schedule_slot(
    schedule_id: int,
    current_user: Student = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Remove an availability slot.
    """
    slot = db.query(StudySchedule).filter(
        StudySchedule.id == schedule_id,
        StudySchedule.student_id == current_user.id
    ).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Schedule slot not found.")
    db.delete(slot)
    db.commit()
    return {"message": "Schedule slot deleted successfully."}


# ─────────────────────────────────────────────
# INTELLIGENT STUDY GROUP FORMATION (TEACHER)
# ─────────────────────────────────────────────

@router.post("/groups", response_model=StudyGroupDetailOut, status_code=status.HTTP_201_CREATED)
def create_study_group(
    req: StudyGroupCreate,
    current_teacher: Student = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    """Create a study group with a shareable join code so students can join directly."""
    _ensure_group_join_code_schema(db)
    study_class = None
    if req.class_id is not None:
        study_class = db.query(StudyClass).filter(
            StudyClass.id == req.class_id,
            StudyClass.is_active.is_(True),
        ).first()
        if study_class and current_teacher.role != "admin" and study_class.teacher_id != current_teacher.id:
            study_class = None
        if not study_class:
            raise HTTPException(status_code=404, detail="Class not found.")

    group_obj = StudyGroup(
        name=req.name.strip(),
        join_code=_generate_group_join_code(db),
        class_id=study_class.id if study_class else None,
        created_by=current_teacher.id,
        status="active",
        created_at=datetime.datetime.utcnow(),
    )
    db.add(group_obj)
    db.commit()
    db.refresh(group_obj)
    return _build_group_detail(db, group_obj)


@router.post("/groups/join")
def join_study_group(
    req: GroupJoinRequest,
    current_student: Student = Depends(require_student),
    db: Session = Depends(get_db),
):
    """Join an active study group using its join code."""
    _ensure_group_join_code_schema(db)
    normalized_code = req.join_code.strip().upper()
    group = db.query(StudyGroup).filter(
        func.upper(func.trim(StudyGroup.join_code)) == normalized_code,
        StudyGroup.status == "active",
    ).first()
    if not group:
        raise HTTPException(
            status_code=404,
            detail="Group code is invalid or the study group is not active yet.",
        )

    existing_member = db.query(GroupMember).filter(
        GroupMember.group_id == group.id,
        GroupMember.student_id == current_student.id,
    ).first()
    if not existing_member:
        member_count = db.query(GroupMember.id).filter(
            GroupMember.group_id == group.id
        ).count()
        db.add(GroupMember(
            group_id=group.id,
            student_id=current_student.id,
            role="lead" if member_count == 0 else "member",
            joined_at=datetime.datetime.utcnow(),
        ))

    if group.class_id is not None:
        enrollment = db.query(ClassEnrollment).filter(
            ClassEnrollment.class_id == group.class_id,
            ClassEnrollment.student_id == current_student.id,
        ).first()
        if not enrollment:
            db.add(ClassEnrollment(
                class_id=group.class_id,
                student_id=current_student.id,
            ))
        study_class = db.query(StudyClass).filter(StudyClass.id == group.class_id).first()
        if study_class and current_student.profile:
            if not (current_student.profile.course or "").strip():
                current_student.profile.course = study_class.course
            if not (current_student.profile.college or "").strip():
                current_student.profile.college = study_class.curriculum
            if not (current_student.profile.semester or "").strip():
                current_student.profile.semester = study_class.academic_year

    db.commit()
    db.refresh(group)
    _sync_group_teaching_pairs(db, group)
    db.refresh(group)
    return {
        "message": f"Joined {group.name}.",
        "group": _build_group_detail(db, group),
    }


@router.post("/groups/generate", response_model=List[StudyGroupDetailOut])
def generate_study_groups(
    req: GenerateGroupsRequest = GenerateGroupsRequest(),
    current_user: Student = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    """
    Teacher Only: Execute the Optimization Grouping Matcher.
    Partitions students into balanced groups of 3 to 5 where weak topics are
    covered by strong members, persists to PostgreSQL, and computes peer teaching pairs.
    """
    _ensure_group_join_code_schema(db)
    study_class = None
    if req.class_id is not None:
        study_class = db.query(StudyClass).filter(
            StudyClass.id == req.class_id,
            StudyClass.is_active.is_(True),
        ).first()
        if study_class and current_user.role != "admin" and study_class.teacher_id != current_user.id:
            study_class = None
        if not study_class:
            raise HTTPException(status_code=404, detail="Class not found.")
        students = db.query(Student).join(ClassEnrollment).filter(
            ClassEnrollment.class_id == study_class.id,
            Student.role == "student",
        ).all()
    else:
        students = db.query(Student).filter(Student.role == "student").all()

    if len(students) < req.min_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"At least {req.min_size} enrolled students are required to form a group.",
        )

    profiles = db.query(StudentProfile).filter(
        StudentProfile.student_id.in_([student.id for student in students])
    ).all()
    profile_by_student = {profile.student_id: profile for profile in profiles}
    cohorts: Dict[tuple, List[Student]] = {}
    for s in students:
        profile = profile_by_student.get(s.id)
        cohort_key = tuple(
            (value or "General").strip().casefold()
            for value in (
                profile.course if profile else None,
                profile.college if profile else None,
                profile.semester if profile else None,
            )
        )
        cohorts.setdefault(cohort_key, []).append(s)

    eligible_cohorts = {
        key: cohort_students
        for key, cohort_students in cohorts.items()
        if len(cohort_students) >= req.min_size
    }
    if not eligible_cohorts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"At least {req.min_size} students must share the same class and course scope "
                "to form a peer study group."
            ),
        )

    # 2. Build skill profiles and match within each cohort.
    formed_groups = []
    for cohort_key, cohort_students in sorted(eligible_cohorts.items()):
        student_payloads = []
        for s in cohort_students:
            skills = db.query(SkillProfile).filter(SkillProfile.student_id == s.id).all()
            weak_topics = [sp.topic for sp in skills if sp.status == "weak"]
            strong_topics = [sp.topic for sp in skills if sp.status == "strong"]
            mastery = {sp.topic: sp.mastery_score for sp in skills}

            student_payloads.append({
                "id": s.id,
                "name": s.name,
                "weak_topics": weak_topics,
                "strong_topics": strong_topics,
                "mastery_scores": mastery,
            })

        cohort_groups = form_balanced_study_groups(
            students=student_payloads,
            min_size=req.min_size,
            max_size=req.max_size,
        )
        cohort_label = " / ".join(
            value for value in (
                profile_by_student[cohort_students[0].id].course
                if cohort_students[0].id in profile_by_student else None,
                profile_by_student[cohort_students[0].id].college
                if cohort_students[0].id in profile_by_student else None,
                profile_by_student[cohort_students[0].id].semester
                if cohort_students[0].id in profile_by_student else None,
            )
            if value
        ) or "General"
        for group_data in cohort_groups:
            group_data["group_name"] = f"{cohort_label} - {group_data['group_name']}"
        formed_groups.extend(cohort_groups)

    if not formed_groups:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not enough students in a matching course scope to form groups.",
        )

    if req.reset_existing:
        old_query = db.query(StudyGroup).filter(
            StudyGroup.status.in_(["active", "pending"])
        )
        if study_class:
            old_query = old_query.filter(StudyGroup.class_id == study_class.id)
        else:
            old_query = old_query.filter(
                StudyGroup.class_id.is_(None),
                StudyGroup.created_by == current_user.id,
            )
        old_groups = old_query.all()
        for og in old_groups:
            db.delete(og)
        db.commit()

    # 3. Persist to PostgreSQL
    results: List[StudyGroupDetailOut] = []

    for g_data in formed_groups:
        group_obj = StudyGroup(
            name=g_data["group_name"],
            join_code=_generate_group_join_code(db),
            class_id=study_class.id if study_class else None,
            created_by=current_user.id,
            status="pending",
            created_at=datetime.datetime.utcnow(),
        )
        db.add(group_obj)
        db.commit()
        db.refresh(group_obj)

        # Add Members
        members_summary: List[GroupMemberSummary] = []
        member_ids = [m["id"] for m in g_data["members"]]
        member_names = {m["id"]: m["name"] for m in g_data["members"]}

        for idx, m_dict in enumerate(g_data["members"]):
            role = "lead" if idx == 0 else "member"
            gm = GroupMember(
                group_id=group_obj.id,
                student_id=m_dict["id"],
                role=role,
                joined_at=datetime.datetime.utcnow(),
            )
            db.add(gm)
            members_summary.append(GroupMemberSummary(
                student_id=m_dict["id"],
                name=m_dict["name"],
                role=role,
                strong_topics=m_dict["strong_topics"],
                weak_topics=m_dict["weak_topics"],
            ))
        db.commit()

        # Generate & Persist Peer-Teaching Pairs
        teaching_pairs_raw = generate_peer_teaching_recommendations(g_data["members"])
        teaching_pairs_out: List[PeerTeachingItem] = []

        for p in teaching_pairs_raw:
            # Find topic_id if exists
            topic_record = db.query(Topic).filter(Topic.name == p["topic_name"]).first()
            topic_id = topic_record.id if topic_record else None

            tp_obj = TeachingPair(
                group_id=group_obj.id,
                tutor_id=p["tutor_id"],
                learner_id=p["learner_id"],
                topic_id=topic_id,
                reason=p["reason"],
                status="recommended",
            )
            db.add(tp_obj)
            db.commit()
            db.refresh(tp_obj)

            teaching_pairs_out.append(PeerTeachingItem(
                id=tp_obj.id,
                tutor_id=p["tutor_id"],
                tutor_name=p["tutor_name"],
                learner_id=p["learner_id"],
                learner_name=p["learner_name"],
                topic_name=p["topic_name"],
                reason=p["reason"],
                status="recommended",
            ))

        # Calculate Common Schedules
        schedules_by_member: Dict[int, List[Dict[str, Any]]] = {}
        for sid in member_ids:
            sched_slots = db.query(StudySchedule).filter(
                StudySchedule.student_id == sid,
                StudySchedule.is_available == True
            ).all()
            schedules_by_member[sid] = [
                {
                    "day_of_week": sl.day_of_week,
                    "start_time": sl.start_time,
                    "end_time": sl.end_time,
                    "study_mode": sl.study_mode,
                }
                for sl in sched_slots
            ]

        common_times = match_study_schedules(schedules_by_member, member_names)

        cov_metrics = g_data["coverage_metrics"]
        results.append(StudyGroupDetailOut(
            id=group_obj.id,
            name=group_obj.name,
            join_code=group_obj.join_code,
            class_id=group_obj.class_id,
            status=group_obj.status,
            member_count=len(members_summary),
            coverage_rate=cov_metrics["coverage_rate"],
            covered_topics=cov_metrics["covered_topics"],
            uncovered_topics=cov_metrics["uncovered_topics"],
            members=members_summary,
            teaching_pairs=teaching_pairs_out,
            common_schedules=common_times[:4], # top 4 sessions
            progress_summary=_group_progress_summary(db, group_obj, member_ids),
            created_at=group_obj.created_at,
        ))

    return results


@router.patch("/groups/{group_id}/review")
def review_study_group(
    group_id: int,
    req: GroupReviewRequest,
    current_teacher: Student = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    _ensure_group_join_code_schema(db)
    group = db.query(StudyGroup).filter(StudyGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Study group not found.")
    if current_teacher.role != "admin" and group.created_by != current_teacher.id:
        owns_class = group.class_id is not None and db.query(StudyClass.id).filter(
            StudyClass.id == group.class_id,
            StudyClass.teacher_id == current_teacher.id,
        ).first() is not None
        if not owns_class:
            raise HTTPException(status_code=404, detail="Study group not found.")

    if not group.join_code:
        group.join_code = _generate_group_join_code(db)
    group.status = "active" if req.decision == "approve" else "archived"
    db.commit()
    return {"id": group.id, "status": group.status, "join_code": group.join_code}


# ─────────────────────────────────────────────
# VIEW STUDY GROUPS
# ─────────────────────────────────────────────

@router.get("/groups", response_model=List[StudyGroupDetailOut])
def list_study_groups(
    current_user: Student = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List all active study groups with member profiles, coverage rates, and teaching pairs.
    """
    _ensure_group_join_code_schema(db)
    query = db.query(StudyGroup)
    if current_user.role == "teacher":
        class_ids = db.query(StudyClass.id).filter(
            StudyClass.teacher_id == current_user.id
        )
        query = query.filter(or_(
            StudyGroup.created_by == current_user.id,
            StudyGroup.class_id.in_(class_ids),
        )).filter(StudyGroup.status.in_(["active", "pending", "archived"]))
    elif current_user.role == "admin":
        query = query.filter(StudyGroup.status.in_(["active", "pending", "archived"]))
    else:
        query = query.join(GroupMember).filter(
            GroupMember.student_id == current_user.id,
            StudyGroup.status == "active",
        )
    groups = query.order_by(StudyGroup.name).all()
    return [_build_group_detail(db, g) for g in groups]


@router.get("/groups/my", response_model=Optional[StudyGroupDetailOut])
def get_my_study_group(
    current_user: Student = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Student View: Returns the student's assigned study group, peer tutors,
    peers they can teach, and common study schedules.
    """
    _ensure_group_join_code_schema(db)
    membership = (
        db.query(GroupMember)
        .join(StudyGroup)
        .filter(
            GroupMember.student_id == current_user.id,
            StudyGroup.status == "active"
        )
        .order_by(GroupMember.joined_at.desc(), GroupMember.id.desc())
        .first()
    )
    if not membership or not membership.group:
        return None

    return _build_group_detail(db, membership.group)
