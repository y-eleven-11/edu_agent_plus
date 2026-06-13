"""Teaching-loop routes for assignments, batch grading, review, and analytics."""

from __future__ import annotations

import csv
import io
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from langchain_core.messages import HumanMessage

from api.deps import get_current_user, get_graph
from data.product_objects import (
    create_teaching_assignment,
    delete_teaching_assignment,
    get_assignment_statistics,
    get_assignment_submission,
    get_teaching_assignment,
    import_assignment_submissions,
    list_assignment_submissions,
    list_teaching_assignments,
    update_assignment_submission_grade,
    update_teaching_assignment,
)
from models.request import (
    AssignmentSubmissionImportRequest,
    AssignmentSubmissionReviewRequest,
    TeachingAssignmentRequest,
)

router = APIRouter(prefix="/api/assignments", tags=["教学闭环"])


def _parse_csv_rows(text: str) -> list[dict]:
    if not text.strip():
        return []
    reader = csv.DictReader(io.StringIO(text.strip()))
    rows = []
    for row in reader:
        rows.append(
            {
                "student_name": row.get("student_name") or row.get("姓名") or row.get("name") or "",
                "student_identifier": row.get("student_identifier") or row.get("学号") or row.get("student_id") or "",
                "answer": row.get("answer") or row.get("答案") or row.get("student_answer") or "",
            }
        )
    return rows


@router.get("")
async def assignment_list(
    keyword: str | None = Query(default=None),
    status: str | None = Query(default=None),
    knowledge_point_id: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {
        "items": await list_teaching_assignments(
            user["user_id"],
            keyword=keyword,
            status=status,
            knowledge_point_id=knowledge_point_id,
        )
    }


@router.post("")
async def assignment_create(req: TeachingAssignmentRequest, user: dict = Depends(get_current_user)):
    item_id = await create_teaching_assignment(
        owner_user_id=user["user_id"],
        title=req.title,
        subject=req.subject,
        question=req.question,
        standard_answer=req.standard_answer,
        knowledge_point_id=req.knowledge_point_id,
        due_at=req.due_at,
        status=req.status,
    )
    return await get_teaching_assignment(user["user_id"], item_id)


@router.get("/{assignment_id}")
async def assignment_detail(assignment_id: str, user: dict = Depends(get_current_user)):
    item = await get_teaching_assignment(user["user_id"], assignment_id)
    if not item:
        raise HTTPException(status_code=404, detail="作业不存在")
    return item


@router.put("/{assignment_id}")
async def assignment_update(
    assignment_id: str,
    req: TeachingAssignmentRequest,
    user: dict = Depends(get_current_user),
):
    item = await update_teaching_assignment(
        user["user_id"],
        assignment_id,
        title=req.title,
        subject=req.subject,
        question=req.question,
        standard_answer=req.standard_answer,
        knowledge_point_id=req.knowledge_point_id,
        due_at=req.due_at,
        status=req.status,
    )
    if not item:
        raise HTTPException(status_code=404, detail="作业不存在")
    return item


@router.delete("/{assignment_id}")
async def assignment_delete(assignment_id: str, user: dict = Depends(get_current_user)):
    if not await delete_teaching_assignment(user["user_id"], assignment_id):
        raise HTTPException(status_code=404, detail="作业不存在")
    return {"ok": True}


@router.get("/{assignment_id}/submissions")
async def submission_list(
    assignment_id: str,
    status: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    if not await get_teaching_assignment(user["user_id"], assignment_id):
        raise HTTPException(status_code=404, detail="作业不存在")
    return {
        "items": await list_assignment_submissions(
            user["user_id"],
            assignment_id,
            status=status,
            keyword=keyword,
        )
    }


@router.post("/{assignment_id}/submissions/import")
async def submission_import(
    assignment_id: str,
    req: AssignmentSubmissionImportRequest,
    user: dict = Depends(get_current_user),
):
    if not await get_teaching_assignment(user["user_id"], assignment_id):
        raise HTTPException(status_code=404, detail="作业不存在")
    items = list(req.items or [])
    items.extend(_parse_csv_rows(req.csv_text))
    saved = await import_assignment_submissions(
        owner_user_id=user["user_id"],
        assignment_id=assignment_id,
        items=items,
    )
    return {"items": saved, "count": len(saved)}


@router.post("/{assignment_id}/batch-grade")
async def assignment_batch_grade(
    assignment_id: str,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    assignment = await get_teaching_assignment(user["user_id"], assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    submissions = await list_assignment_submissions(user["user_id"], assignment_id, status="pending")
    await update_teaching_assignment(user["user_id"], assignment_id, status="grading")
    graded = []
    for submission in submissions:
        thread_id = str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        message = (
            f"批改{assignment['subject']}作业：题目「{assignment['question']}」，"
            f"学生答案「{submission['answer']}」"
        )
        if assignment.get("standard_answer"):
            message += f"，标准答案「{assignment['standard_answer']}」"
        result = await graph.ainvoke(
            {
                "messages": [HumanMessage(content=message)],
                "intent": "grade_homework",
                "task_data": {
                    "subject": assignment["subject"],
                    "question": assignment["question"],
                    "student_answer": submission["answer"],
                    "standard_answer": assignment.get("standard_answer", ""),
                },
            },
            config=config,
        )
        data = result.get("task_data") or {}
        confidence = float(data.get("confidence", 0.0))
        status = "review_required" if confidence < 0.7 else "graded"
        saved = await update_assignment_submission_grade(
            user["user_id"],
            submission["id"],
            status=status,
            total_score=data.get("total_score", 0),
            confidence=confidence,
            feedback=data.get("overall_feedback", ""),
            rubric_items=data.get("rubric_items", []),
            suggestions=data.get("suggestions", []),
        )
        graded.append(saved)
    await update_teaching_assignment(user["user_id"], assignment_id, status="completed")
    return {"items": graded, "count": len(graded)}


@router.put("/submissions/{submission_id}/review")
async def submission_review(
    submission_id: str,
    req: AssignmentSubmissionReviewRequest,
    user: dict = Depends(get_current_user),
):
    current = await get_assignment_submission(user["user_id"], submission_id)
    if not current:
        raise HTTPException(status_code=404, detail="提交记录不存在")
    item = await update_assignment_submission_grade(
        user["user_id"],
        submission_id,
        status=req.status,
        total_score=req.total_score,
        feedback=req.feedback,
        rubric_items=req.rubric_items,
        suggestions=req.suggestions,
        review_feedback=req.review_feedback,
    )
    return item


@router.get("/{assignment_id}/statistics")
async def assignment_statistics(assignment_id: str, user: dict = Depends(get_current_user)):
    if not await get_teaching_assignment(user["user_id"], assignment_id):
        raise HTTPException(status_code=404, detail="作业不存在")
    return await get_assignment_statistics(user["user_id"], assignment_id)


@router.get("/{assignment_id}/analysis")
async def assignment_analysis(assignment_id: str, user: dict = Depends(get_current_user)):
    assignment = await get_teaching_assignment(user["user_id"], assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    stats = await get_assignment_statistics(user["user_id"], assignment_id)
    weak_points = stats.get("weak_points") or []
    if weak_points:
        summary = "学生主要薄弱点集中在：" + "、".join([item["text"] for item in weak_points[:3]])
    elif stats.get("average_score") is None:
        summary = "暂无已批改数据，完成批量批改后将生成学情分析。"
    else:
        summary = "整体掌握情况较稳定，可结合低分学生反馈进行针对性讲解。"
    recommendations = [
        {
            "title": f"{assignment['title']} 补救练习 {idx + 1}",
            "target": item["text"],
            "prompt": f"围绕「{assignment['question']}」和薄弱点「{item['text']}」生成 3 道由易到难的补救练习。",
        }
        for idx, item in enumerate(weak_points[:5])
    ]
    if not recommendations:
        recommendations = [
            {
                "title": "基础巩固练习",
                "target": assignment.get("knowledge_point_title") or assignment["subject"],
                "prompt": f"围绕「{assignment['question']}」生成 3 道基础巩固题。",
            }
        ]
    return {"summary": summary, "statistics": stats, "recommendations": recommendations}
