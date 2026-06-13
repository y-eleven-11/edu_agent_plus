"""
出题路由 - 生成题目（SSE流式 + 非流式）
"""
import json
import uuid
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from api.deps import get_current_user, get_graph
from data.product_objects import (
    delete_question_set,
    get_question_set,
    list_question_sets,
    save_question_set,
    update_question_set,
)
from models.request import QuestionRequest, QuestionSetUpdateRequest
from models.response import QuestionResponse

router = APIRouter(prefix="/api/question", tags=["出题"])


@router.post("/generate/stream")
async def question_generate_stream(
    req: QuestionRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """SSE流式出题"""
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    # 构造出题消息
    message = f"请生成{req.count}道{req.subject}{req.difficulty}难度的{req.question_type}题"
    if req.topic:
        message += f"，主题是{req.topic}"

    # 设置task_data
    initial_state = {
        "messages": [HumanMessage(content=message)],
        "task_data": {
            "subject": req.subject,
            "topic": req.topic,
            "count": req.count,
            "difficulty": req.difficulty,
            "question_type": req.question_type,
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

            state = await graph.aget_state(config)
            task_data = state.values.get("task_data", {}) if state and state.values else {}
            questions = task_data.get("questions", [])
            question_set_id = None
            if questions:
                question_set_id = await save_question_set(
                    owner_user_id=user["user_id"],
                    subject=task_data.get("subject", req.subject),
                    topic=task_data.get("topic", req.topic),
                    difficulty=req.difficulty,
                    question_type=req.question_type,
                    questions=questions,
                    thread_id=thread_id,
                    knowledge_point_id=req.knowledge_point_id,
                )

            yield f"data: {json.dumps({'type': 'done', 'thread_id': thread_id, 'question_set_id': question_set_id}, ensure_ascii=False)}\n\n"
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


@router.post("/generate", response_model=QuestionResponse)
async def question_generate(
    req: QuestionRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """非流式出题"""
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    message = f"请生成{req.count}道{req.subject}{req.difficulty}难度的{req.question_type}题"
    if req.topic:
        message += f"，主题是{req.topic}"

    initial_state = {
        "messages": [HumanMessage(content=message)],
        "task_data": {
            "subject": req.subject,
            "topic": req.topic,
            "count": req.count,
            "difficulty": req.difficulty,
            "question_type": req.question_type,
        },
    }

    result = await graph.ainvoke(initial_state, config=config)
    last_msg = result["messages"][-1]
    task_data = result.get("task_data") or {}
    questions = task_data.get("questions", [])
    question_set_id = None
    if questions:
        question_set_id = await save_question_set(
            owner_user_id=user["user_id"],
            subject=task_data.get("subject", req.subject),
            topic=task_data.get("topic", req.topic),
            difficulty=req.difficulty,
            question_type=req.question_type,
            questions=questions,
            thread_id=thread_id,
            knowledge_point_id=req.knowledge_point_id,
        )

    return QuestionResponse(
        questions=questions,
        subject=req.subject,
        topic=req.topic,
        thread_id=thread_id,
        question_set_id=question_set_id,
    )


@router.get("/history")
async def question_history(
    keyword: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    question_type: str | None = Query(default=None),
    favorite: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    """题集历史列表。"""
    return {
        "items": await list_question_sets(
            user["user_id"],
            keyword=keyword,
            subject=subject,
            difficulty=difficulty,
            question_type=question_type,
            favorite=favorite,
        )
    }


@router.get("/history/{question_set_id}")
async def question_history_detail(
    question_set_id: str,
    user: dict = Depends(get_current_user),
):
    """题集详情。"""
    item = await get_question_set(user["user_id"], question_set_id)
    if not item:
        raise HTTPException(status_code=404, detail="题集不存在")
    return item


@router.put("/history/{question_set_id}")
async def question_history_update(
    question_set_id: str,
    req: QuestionSetUpdateRequest,
    user: dict = Depends(get_current_user),
):
    """编辑题集并保存到题库。"""
    item = await update_question_set(
        user["user_id"],
        question_set_id,
        title=req.title,
        subject=req.subject,
        topic=req.topic,
        difficulty=req.difficulty,
        question_type=req.question_type,
        questions=req.questions,
        favorite=req.favorite,
        knowledge_point_id=req.knowledge_point_id,
    )
    if not item:
        raise HTTPException(status_code=404, detail="题集不存在")
    return item


@router.patch("/history/{question_set_id}/favorite")
async def question_history_favorite(
    question_set_id: str,
    favorite: bool = Body(..., embed=True),
    user: dict = Depends(get_current_user),
):
    """收藏或取消收藏题集。"""
    item = await update_question_set(user["user_id"], question_set_id, favorite=favorite)
    if not item:
        raise HTTPException(status_code=404, detail="题集不存在")
    return item


@router.delete("/history/{question_set_id}")
async def question_history_delete(
    question_set_id: str,
    user: dict = Depends(get_current_user),
):
    """删除题集。"""
    deleted = await delete_question_set(user["user_id"], question_set_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="题集不存在")
    return {"ok": True}
