"""Classroom collaboration routes for teachers and students."""

from pymysql.err import IntegrityError

from fastapi import APIRouter, Depends, HTTPException, Query

from api.deps import get_current_user
from data.product_objects import (
    add_class_student,
    create_class_group,
    delete_class_group,
    get_assignment_statistics,
    get_class_group,
    get_student_profile,
    get_student_recommendations,
    link_assignment_to_class,
    list_class_assignments,
    list_class_groups,
    list_class_students,
    list_student_assignments,
    list_student_submissions,
    update_class_group,
    update_class_student,
    upsert_student_assignment_submission,
)
from models.request import (
    ClassGroupRequest,
    ClassStudentRequest,
    ClassStudentUpdateRequest,
    PublishAssignmentRequest,
    StudentSubmissionRequest,
)

router = APIRouter(prefix="/api/collaboration", tags=["教学协同"])


def _require_teacher(user: dict) -> None:
    if user.get("role") not in {"admin", "teacher"}:
        raise HTTPException(status_code=403, detail="仅教师或管理员可管理班级")


def _require_student(user: dict) -> None:
    if user.get("role") != "student":
        raise HTTPException(status_code=403, detail="仅学生账号可访问学生端")


@router.get("/classes")
async def classes(
    keyword: str | None = Query(default=None),
    active: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    _require_teacher(user)
    return {"items": await list_class_groups(user["user_id"], keyword=keyword, active=active)}


@router.post("/classes")
async def class_create(req: ClassGroupRequest, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    item_id = await create_class_group(
        owner_user_id=user["user_id"],
        name=req.name,
        subject=req.subject,
        grade=req.grade,
        description=req.description,
    )
    if req.active is not None:
        return await update_class_group(user["user_id"], item_id, active=req.active)
    return await get_class_group(user["user_id"], item_id)


@router.get("/classes/{class_id}")
async def class_detail(class_id: str, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    item = await get_class_group(user["user_id"], class_id)
    if not item:
        raise HTTPException(status_code=404, detail="班级不存在")
    return item


@router.put("/classes/{class_id}")
async def class_update(class_id: str, req: ClassGroupRequest, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    item = await update_class_group(
        user["user_id"],
        class_id,
        name=req.name,
        subject=req.subject,
        grade=req.grade,
        description=req.description,
        active=req.active,
    )
    if not item:
        raise HTTPException(status_code=404, detail="班级不存在")
    return item


@router.delete("/classes/{class_id}")
async def class_delete(class_id: str, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    if not await delete_class_group(user["user_id"], class_id):
        raise HTTPException(status_code=404, detail="班级不存在")
    return {"ok": True}


@router.get("/classes/{class_id}/students")
async def students(
    class_id: str,
    keyword: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    _require_teacher(user)
    if not await get_class_group(user["user_id"], class_id):
        raise HTTPException(status_code=404, detail="班级不存在")
    return {"items": await list_class_students(user["user_id"], class_id, keyword=keyword)}


@router.post("/classes/{class_id}/students")
async def student_create(class_id: str, req: ClassStudentRequest, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    if not await get_class_group(user["user_id"], class_id):
        raise HTTPException(status_code=404, detail="班级不存在")
    try:
        return await add_class_student(
            owner_user_id=user["user_id"],
            class_id=class_id,
            username=req.username,
            password=req.password,
            student_name=req.student_name,
            student_identifier=req.student_identifier,
        )
    except IntegrityError:
        raise HTTPException(status_code=400, detail="学生账号用户名已存在")


@router.put("/students/{student_id}")
async def student_update(student_id: str, req: ClassStudentUpdateRequest, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    item = await update_class_student(
        user["user_id"],
        student_id,
        student_name=req.student_name,
        student_identifier=req.student_identifier,
        password=req.password,
        active=req.active,
    )
    if not item:
        raise HTTPException(status_code=404, detail="学生不存在")
    return item


@router.get("/classes/{class_id}/assignments")
async def class_assignments(class_id: str, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    if not await get_class_group(user["user_id"], class_id):
        raise HTTPException(status_code=404, detail="班级不存在")
    return {"items": await list_class_assignments(user["user_id"], class_id)}


@router.post("/classes/{class_id}/assignments")
async def class_assignment_publish(
    class_id: str,
    req: PublishAssignmentRequest,
    user: dict = Depends(get_current_user),
):
    _require_teacher(user)
    if not await get_class_group(user["user_id"], class_id):
        raise HTTPException(status_code=404, detail="班级不存在")
    return await link_assignment_to_class(user["user_id"], class_id, req.assignment_id)


@router.get("/classes/{class_id}/dashboard")
async def class_dashboard(class_id: str, user: dict = Depends(get_current_user)):
    _require_teacher(user)
    class_item = await get_class_group(user["user_id"], class_id)
    if not class_item:
        raise HTTPException(status_code=404, detail="班级不存在")
    students = await list_class_students(user["user_id"], class_id)
    assignments = await list_class_assignments(user["user_id"], class_id)
    stats = []
    for assignment in assignments[:10]:
        item = await get_assignment_statistics(user["user_id"], assignment["id"])
        stats.append({"assignment_id": assignment["id"], "title": assignment["title"], **item})
    return {"class": class_item, "students": students, "assignments": assignments, "statistics": stats}


@router.get("/student/me")
async def student_me(user: dict = Depends(get_current_user)):
    _require_student(user)
    profile = await get_student_profile(user["user_id"])
    if not profile:
        raise HTTPException(status_code=404, detail="未找到学生班级档案")
    return {"user": user, "profile": profile}


@router.get("/student/assignments")
async def student_assignments(user: dict = Depends(get_current_user)):
    _require_student(user)
    return {"items": await list_student_assignments(user["user_id"])}


@router.post("/student/assignments/{assignment_id}/submit")
async def student_submit(
    assignment_id: str,
    req: StudentSubmissionRequest,
    user: dict = Depends(get_current_user),
):
    _require_student(user)
    item = await upsert_student_assignment_submission(
        student_user_id=user["user_id"],
        assignment_id=assignment_id,
        answer=req.answer,
    )
    if not item:
        raise HTTPException(status_code=404, detail="作业不存在或未发布到当前班级")
    return item


@router.get("/student/submissions")
async def student_submissions(user: dict = Depends(get_current_user)):
    _require_student(user)
    return {"items": await list_student_submissions(user["user_id"])}


@router.get("/student/recommendations")
async def student_recommendations(user: dict = Depends(get_current_user)):
    _require_student(user)
    return {"items": await get_student_recommendations(user["user_id"])}
