"""
课程设计路由 - SSE流式 + 非流式 + 文档上传
"""
import json
import uuid
import io
import logging
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from api.deps import get_current_user, get_graph
from data.product_objects import (
    delete_course_plan,
    get_course_plan,
    list_course_plans,
    save_course_plan,
    update_course_plan,
)
from models.request import CourseDesignRequest, CoursePlanUpdateRequest
from models.response import CourseDesignResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/course", tags=["课程设计"])

# 所需字段
REQUIRED_FIELDS = ["subject", "topic", "target_audience", "duration", "objectives"]

FIELD_LABELS = {
    "subject": "科目",
    "topic": "主题",
    "target_audience": "目标受众",
    "duration": "课时",
    "objectives": "教学目标",
}

# 文件上传限制
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".md"}


def _parse_pdf(content: bytes) -> str:
    """解析PDF文件"""
    import pdfplumber
    text_parts = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


def _parse_docx(content: bytes) -> str:
    """解析Word文件"""
    from docx import Document
    doc = Document(io.BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


def _parse_markdown(content: bytes) -> str:
    """解析Markdown文件"""
    return content.decode("utf-8")


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    """上传文档并提取文本内容"""
    # 校验文件后缀
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，支持 PDF/Word/Markdown"
        )

    # 读取文件内容
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过10MB限制")

    # 解析文件
    try:
        if ext == ".pdf":
            text = _parse_pdf(content)
        elif ext in (".docx", ".doc"):
            text = _parse_docx(content)
        elif ext == ".md":
            text = _parse_markdown(content)
        else:
            raise HTTPException(status_code=400, detail="无法解析该文件格式")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档解析失败: {e}")
        raise HTTPException(status_code=500, detail=f"文档解析失败: {str(e)}")

    if not text.strip():
        raise HTTPException(status_code=400, detail="文档内容为空，无法提取文本")

    return {
        "filename": filename,
        "content": text.strip(),
        "word_count": len(text.strip()),
    }


@router.post("/design/stream")
async def course_design_stream(
    req: CourseDesignRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """SSE流式课程设计"""
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    message = f"请帮我设计一份课程"
    if req.subject:
        message += f"，科目是{req.subject}"
    if req.topic:
        message += f"，主题是{req.topic}"
    if req.target_audience:
        message += f"，面向{req.target_audience}"
    if req.duration:
        message += f"，课时{req.duration}"
    if req.objectives:
        message += f"，教学目标：{req.objectives}"

    # 如果有上传文档内容，附加为参考资料
    if req.document_content:
        message += f"\n\n以下是参考文档内容，请基于此设计课程：\n{req.document_content}"

    # 构造task_data
    task_data = {}
    if req.subject:
        task_data["subject"] = req.subject
    if req.topic:
        task_data["topic"] = req.topic
    if req.target_audience:
        task_data["target_audience"] = req.target_audience
    if req.duration:
        task_data["duration"] = req.duration
    if req.objectives:
        task_data["objectives"] = req.objectives

    initial_state = {
        "messages": [HumanMessage(content=message)],
        "intent": "course_design",
        "task_data": task_data,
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
            values = state.values if state else {}
            messages = values.get("messages") or []
            task_data = values.get("task_data") or {}
            task_step = values.get("task_step")
            status = "completed" if task_step == "completed" else "collecting"
            missing = []
            if status != "completed":
                missing = [f for f in REQUIRED_FIELDS if not task_data.get(f)]

            course_plan_id = None
            content = messages[-1].content if messages else ""
            if status == "completed":
                course_plan_id = await save_course_plan(
                    owner_user_id=user["user_id"],
                    subject=req.subject,
                    topic=req.topic,
                    target_audience=req.target_audience,
                    duration=req.duration,
                    plan=task_data,
                    content=content,
                    thread_id=thread_id,
                    knowledge_point_id=req.knowledge_point_id,
                )

            done_data = {
                "type": "done",
                "thread_id": thread_id,
                "status": status,
                "content": content,
                "missing_fields": [FIELD_LABELS.get(f, f) for f in missing],
                "plan": task_data if status == "completed" else None,
                "course_plan_id": course_plan_id,
            }
            yield f"data: {json.dumps(done_data, ensure_ascii=False)}\n\n"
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


@router.post("/design", response_model=CourseDesignResponse)
async def course_design(
    req: CourseDesignRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """非流式课程设计"""
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    message = f"请帮我设计一份课程"
    if req.subject:
        message += f"，科目是{req.subject}"
    if req.topic:
        message += f"，主题是{req.topic}"
    if req.target_audience:
        message += f"，面向{req.target_audience}"
    if req.duration:
        message += f"，课时{req.duration}"
    if req.objectives:
        message += f"，教学目标：{req.objectives}"

    # 如果有上传文档内容，附加为参考资料
    if req.document_content:
        message += f"\n\n以下是参考文档内容，请基于此设计课程：\n{req.document_content}"

    task_data = {}
    if req.subject:
        task_data["subject"] = req.subject
    if req.topic:
        task_data["topic"] = req.topic
    if req.target_audience:
        task_data["target_audience"] = req.target_audience
    if req.duration:
        task_data["duration"] = req.duration
    if req.objectives:
        task_data["objectives"] = req.objectives

    initial_state = {
        "messages": [HumanMessage(content=message)],
        "intent": "course_design",
        "task_data": task_data,
    }

    result = await graph.ainvoke(initial_state, config=config)
    last_msg = result["messages"][-1] if result.get("messages") else None
    result_task_data = result.get("task_data") or {}

    # 检查是否有缺失字段
    missing = [f for f in REQUIRED_FIELDS if not task_data.get(f)]
    status = "collecting" if missing else "completed"
    content = last_msg.content if last_msg else ""
    course_plan_id = None
    if status == "completed":
        course_plan_id = await save_course_plan(
            owner_user_id=user["user_id"],
            subject=req.subject,
            topic=req.topic,
            target_audience=req.target_audience,
            duration=req.duration,
            plan=result_task_data,
            content=content,
            thread_id=thread_id,
            knowledge_point_id=req.knowledge_point_id,
        )

    return CourseDesignResponse(
        content=content,
        subject=req.subject,
        topic=req.topic,
        status=status,
        missing_fields=[FIELD_LABELS.get(f, f) for f in missing],
        thread_id=thread_id,
        course_plan_id=course_plan_id,
    )


@router.get("/history")
async def course_history(
    keyword: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    favorite: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    """课程方案历史列表。"""
    return {
        "items": await list_course_plans(
            user["user_id"],
            keyword=keyword,
            subject=subject,
            favorite=favorite,
        )
    }


@router.get("/history/{course_plan_id}")
async def course_history_detail(
    course_plan_id: str,
    user: dict = Depends(get_current_user),
):
    """课程方案详情。"""
    item = await get_course_plan(user["user_id"], course_plan_id)
    if not item:
        raise HTTPException(status_code=404, detail="课程方案不存在")
    return item


@router.put("/history/{course_plan_id}")
async def course_history_update(
    course_plan_id: str,
    req: CoursePlanUpdateRequest,
    user: dict = Depends(get_current_user),
):
    """编辑并保存课程方案。"""
    item = await update_course_plan(
        user["user_id"],
        course_plan_id,
        title=req.title,
        subject=req.subject,
        topic=req.topic,
        target_audience=req.target_audience,
        duration=req.duration,
        objectives=req.objectives,
        outline=req.outline,
        materials=req.materials,
        assessment=req.assessment,
        notes=req.notes,
        content=req.content,
        favorite=req.favorite,
        knowledge_point_id=req.knowledge_point_id,
    )
    if not item:
        raise HTTPException(status_code=404, detail="课程方案不存在")
    return item


@router.delete("/history/{course_plan_id}")
async def course_history_delete(
    course_plan_id: str,
    user: dict = Depends(get_current_user),
):
    """删除课程方案。"""
    deleted = await delete_course_plan(user["user_id"], course_plan_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="课程方案不存在")
    return {"ok": True}
