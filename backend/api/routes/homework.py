"""
批改路由 - 作业批改 + 试卷批改 + interrupt续跑
"""
import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from api.deps import get_current_user, get_graph
from data.product_objects import (
    create_review_task,
    delete_submission,
    get_submission,
    list_review_tasks,
    list_submissions,
    save_submission,
    update_submission,
    update_review_task_by_thread,
)
from models.request import (
    HomeworkGradeRequest,
    ExamGradeRequest,
    ReviewActionRequest,
    SubmissionUpdateRequest,
)
from models.response import GradeResponse, ExamGradeResponse, ReviewResponse

router = APIRouter(prefix="/api/homework", tags=["批改"])


@router.post("/grade/stream")
async def homework_grade_stream(
    req: HomeworkGradeRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """SSE流式批改作业"""
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    message = f"批改{req.subject}作业：题目「{req.question}」，学生答案「{req.student_answer}」"
    if req.standard_answer:
        message += f"，标准答案「{req.standard_answer}」"

    initial_state = {
        "messages": [HumanMessage(content=message)],
        "intent": "grade_homework",
        "task_data": {
            "subject": req.subject,
            "question": req.question,
            "student_answer": req.student_answer,
            "standard_answer": req.standard_answer,
        },
    }

    async def event_generator():
        try:
            async for event in graph.astream_events(
                initial_state, config=config, version="v2"
            ):
                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and chunk.content:
                        yield f"data: {json.dumps({'type': 'token', 'content': chunk.content}, ensure_ascii=False)}\n\n"
                elif event["event"] == "on_chain_end":
                    # 检查是否触发了interrupt
                    pass

            state = await graph.aget_state(config)
            task_data = state.values.get("task_data", {}) if state and state.values else {}
            submission_id = None
            review_task_id = None
            if task_data.get("total_score") is not None:
                confidence = float(task_data.get("confidence", 0.0))
                submission_id = await save_submission(
                    owner_user_id=user["user_id"],
                    subject=req.subject,
                    question=req.question,
                    content=req.student_answer,
                    standard_answer=req.standard_answer,
                    total_score=task_data.get("total_score", 0),
                    confidence=confidence,
                    feedback=task_data.get("overall_feedback", ""),
                    rubric_items=task_data.get("rubric_items", []),
                    suggestions=task_data.get("suggestions", []),
                    thread_id=thread_id,
                )
                if confidence < 0.7:
                    review_task_id = await create_review_task(
                        owner_user_id=user["user_id"],
                        object_type="submission",
                        object_id=submission_id,
                        thread_id=thread_id,
                        reason=f"AI 批改置信度较低：{confidence:.2f}",
                        score_before=task_data.get("total_score", 0),
                    )

            yield f"data: {json.dumps({'type': 'done', 'thread_id': thread_id, 'submission_id': submission_id, 'review_task_id': review_task_id}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post("/grade", response_model=GradeResponse)
async def homework_grade(
    req: HomeworkGradeRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """非流式批改作业"""
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    message = f"批改{req.subject}作业：题目「{req.question}」，学生答案「{req.student_answer}」"
    if req.standard_answer:
        message += f"，标准答案「{req.standard_answer}」"

    initial_state = {
        "messages": [HumanMessage(content=message)],
        "intent": "grade_homework",
        "task_data": {
            "subject": req.subject,
            "question": req.question,
            "student_answer": req.student_answer,
            "standard_answer": req.standard_answer,
        },
    }

    result = await graph.ainvoke(initial_state, config=config)
    task_data = result.get("task_data") or {}
    confidence = float(task_data.get("confidence", 0.0))
    submission_id = await save_submission(
        owner_user_id=user["user_id"],
        subject=req.subject,
        question=req.question,
        content=req.student_answer,
        standard_answer=req.standard_answer,
        total_score=task_data.get("total_score", 0),
        confidence=confidence,
        feedback=task_data.get("overall_feedback", ""),
        rubric_items=task_data.get("rubric_items", []),
        suggestions=task_data.get("suggestions", []),
        thread_id=thread_id,
    )
    review_task_id = None
    if confidence < 0.7:
        review_task_id = await create_review_task(
            owner_user_id=user["user_id"],
            object_type="submission",
            object_id=submission_id,
            thread_id=thread_id,
            reason=f"AI 批改置信度较低：{confidence:.2f}",
            score_before=task_data.get("total_score", 0),
        )

    return GradeResponse(
        total_score=task_data.get("total_score", 0),
        rubric_items=task_data.get("rubric_items", []),
        overall_feedback=task_data.get("overall_feedback", ""),
        confidence=confidence,
        suggestions=task_data.get("suggestions", []),
        thread_id=thread_id,
        submission_id=submission_id,
        review_task_id=review_task_id,
    )


@router.post("/exam/stream")
async def exam_grade_stream(
    req: ExamGradeRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """SSE流式批改试卷"""
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "messages": [HumanMessage(content=f"批改{req.subject}试卷")],
        "intent": "grade_exam",
        "task_data": {
            "subject": req.subject,
            "questions": req.questions,
            "student_answers": req.student_answers,
        },
    }

    async def event_generator():
        try:
            async for event in graph.astream_events(
                initial_state, config=config, version="v2"
            ):
                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and chunk.content:
                        yield f"data: {json.dumps({'type': 'token', 'content': chunk.content}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'thread_id': thread_id})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post("/exam", response_model=ExamGradeResponse)
async def exam_grade(
    req: ExamGradeRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """非流式批改试卷"""
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "messages": [HumanMessage(content=f"批改{req.subject}试卷")],
        "intent": "grade_exam",
        "task_data": {
            "subject": req.subject,
            "questions": req.questions,
            "student_answers": req.student_answers,
        },
    }

    result = await graph.ainvoke(initial_state, config=config)
    task_data = result.get("task_data") or {}

    return ExamGradeResponse(
        total_score=task_data.get("total_score", 0),
        question_scores=task_data.get("question_scores", []),
        overall_feedback=task_data.get("overall_feedback", ""),
        confidence=task_data.get("confidence", 0.0),
        thread_id=thread_id,
    )


@router.post("/review", response_model=ReviewResponse)
async def review_action(
    req: ReviewActionRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """人工审核操作（interrupt续跑）"""
    config = {"configurable": {"thread_id": req.thread_id}}

    # 构造审核决策
    decision = {"action": req.action}
    if req.action == "modify" and req.new_score is not None:
        decision["new_score"] = req.new_score
    if req.feedback:
        decision["feedback"] = req.feedback

    # 使用Command恢复interrupt的图执行
    result = await graph.ainvoke(
        Command(resume=decision),
        config=config,
    )

    last_msg = result["messages"][-1] if result.get("messages") else None
    task_data = result.get("task_data") or {}

    action_map = {
        "approve": "approved",
        "modify": "modified",
        "reject": "rejected",
    }
    status = action_map.get(req.action, "approved")
    await update_review_task_by_thread(
        owner_user_id=user["user_id"],
        thread_id=req.thread_id,
        status=status,
        score_after=req.new_score,
        feedback=req.feedback or "",
    )

    return ReviewResponse(
        status=status,
        message=last_msg.content if last_msg else "审核完成",
        thread_id=req.thread_id,
        score=task_data if task_data else None,
    )


@router.get("/history")
async def grade_history(
    keyword: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    status: str | None = Query(default=None),
    favorite: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    """作业提交/批改历史列表。"""
    return {
        "items": await list_submissions(
            user["user_id"],
            keyword=keyword,
            subject=subject,
            status=status,
            favorite=favorite,
        )
    }


@router.get("/history/{submission_id}")
async def grade_history_detail(
    submission_id: str,
    user: dict = Depends(get_current_user),
):
    """作业提交/批改详情。"""
    item = await get_submission(user["user_id"], submission_id)
    if not item:
        raise HTTPException(status_code=404, detail="批改记录不存在")
    return item


@router.put("/history/{submission_id}")
async def grade_history_update(
    submission_id: str,
    req: SubmissionUpdateRequest,
    user: dict = Depends(get_current_user),
):
    """编辑并保存批改结果。"""
    item = await update_submission(
        user["user_id"],
        submission_id,
        title=req.title,
        subject=req.subject,
        question=req.question,
        content=req.content,
        standard_answer=req.standard_answer,
        status=req.status,
        total_score=req.total_score,
        confidence=req.confidence,
        feedback=req.feedback,
        rubric_items=req.rubric_items,
        suggestions=req.suggestions,
        favorite=req.favorite,
    )
    if not item:
        raise HTTPException(status_code=404, detail="批改记录不存在")
    return item


@router.delete("/history/{submission_id}")
async def grade_history_delete(
    submission_id: str,
    user: dict = Depends(get_current_user),
):
    """删除批改记录。"""
    deleted = await delete_submission(user["user_id"], submission_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="批改记录不存在")
    return {"ok": True}


@router.get("/review/tasks")
async def review_task_list(
    status: str | None = None,
    user: dict = Depends(get_current_user),
):
    """人工审核任务列表。"""
    return {"items": await list_review_tasks(user["user_id"], status=status)}
