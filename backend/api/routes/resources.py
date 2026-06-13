"""Teacher resource library routes."""

from __future__ import annotations

import io
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from api.deps import get_current_user
from core.llm_factory import llm
from data.product_objects import (
    create_knowledge_point,
    create_resource_chapter,
    create_resource_course,
    delete_knowledge_document,
    delete_knowledge_point,
    delete_resource_chapter,
    delete_resource_course,
    get_knowledge_context,
    get_knowledge_document,
    get_knowledge_point,
    get_resource_chapter,
    get_resource_course,
    list_course_plans,
    list_knowledge_documents,
    list_knowledge_points,
    list_question_sets,
    list_resource_chapters,
    list_resource_courses,
    save_course_plan,
    save_knowledge_document,
    save_question_set,
    update_knowledge_document,
    update_knowledge_point,
    update_resource_chapter,
    update_resource_course,
)
from models.request import (
    GenerateFromKnowledgeRequest,
    KnowledgeDocumentRequest,
    KnowledgePointRequest,
    ResourceChapterRequest,
    ResourceCourseRequest,
)
from models.schemas import CoursePlan, QuestionSet

router = APIRouter(prefix="/api/resources", tags=["资源库"])

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".md", ".txt"}


def _parse_pdf(content: bytes) -> str:
    import pdfplumber

    text_parts = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


def _parse_docx(content: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(content))
    return "\n\n".join([p.text for p in doc.paragraphs if p.text.strip()])


def _parse_text(content: bytes) -> str:
    return content.decode("utf-8", errors="ignore")


def _brief(text: str, limit: int = 500) -> str:
    compact = " ".join(text.split())
    return compact[:limit]


@router.get("/courses")
async def course_list(
    keyword: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    favorite: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {"items": await list_resource_courses(user["user_id"], keyword=keyword, subject=subject, favorite=favorite)}


@router.post("/courses")
async def course_create(req: ResourceCourseRequest, user: dict = Depends(get_current_user)):
    item_id = await create_resource_course(
        owner_user_id=user["user_id"],
        title=req.title,
        subject=req.subject,
        description=req.description,
    )
    if req.favorite is not None:
        return await update_resource_course(user["user_id"], item_id, favorite=req.favorite)
    return await get_resource_course(user["user_id"], item_id)


@router.put("/courses/{course_id}")
async def course_update(course_id: str, req: ResourceCourseRequest, user: dict = Depends(get_current_user)):
    item = await update_resource_course(
        user["user_id"],
        course_id,
        title=req.title,
        subject=req.subject,
        description=req.description,
        favorite=req.favorite,
    )
    if not item:
        raise HTTPException(status_code=404, detail="课程不存在")
    return item


@router.delete("/courses/{course_id}")
async def course_delete(course_id: str, user: dict = Depends(get_current_user)):
    if not await delete_resource_course(user["user_id"], course_id):
        raise HTTPException(status_code=404, detail="课程不存在")
    return {"ok": True}


@router.get("/chapters")
async def chapter_list(
    course_id: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {"items": await list_resource_chapters(user["user_id"], course_id=course_id, keyword=keyword)}


@router.post("/chapters")
async def chapter_create(req: ResourceChapterRequest, user: dict = Depends(get_current_user)):
    item_id = await create_resource_chapter(
        owner_user_id=user["user_id"],
        course_id=req.course_id,
        title=req.title,
        description=req.description,
        sort_order=req.sort_order,
    )
    return await get_resource_chapter(user["user_id"], item_id)


@router.put("/chapters/{chapter_id}")
async def chapter_update(chapter_id: str, req: ResourceChapterRequest, user: dict = Depends(get_current_user)):
    item = await update_resource_chapter(
        user["user_id"],
        chapter_id,
        course_id=req.course_id,
        title=req.title,
        description=req.description,
        sort_order=req.sort_order,
    )
    if not item:
        raise HTTPException(status_code=404, detail="章节不存在")
    return item


@router.delete("/chapters/{chapter_id}")
async def chapter_delete(chapter_id: str, user: dict = Depends(get_current_user)):
    if not await delete_resource_chapter(user["user_id"], chapter_id):
        raise HTTPException(status_code=404, detail="章节不存在")
    return {"ok": True}


@router.get("/knowledge-points")
async def knowledge_point_list(
    course_id: str | None = Query(default=None),
    chapter_id: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {
        "items": await list_knowledge_points(
            user["user_id"],
            course_id=course_id,
            chapter_id=chapter_id,
            keyword=keyword,
        )
    }


@router.post("/knowledge-points")
async def knowledge_point_create(req: KnowledgePointRequest, user: dict = Depends(get_current_user)):
    item_id = await create_knowledge_point(
        owner_user_id=user["user_id"],
        course_id=req.course_id,
        chapter_id=req.chapter_id,
        title=req.title,
        description=req.description,
        tags=req.tags,
        sort_order=req.sort_order,
    )
    return await get_knowledge_point(user["user_id"], item_id)


@router.put("/knowledge-points/{point_id}")
async def knowledge_point_update(point_id: str, req: KnowledgePointRequest, user: dict = Depends(get_current_user)):
    item = await update_knowledge_point(
        user["user_id"],
        point_id,
        course_id=req.course_id,
        chapter_id=req.chapter_id,
        title=req.title,
        description=req.description,
        tags=req.tags,
        sort_order=req.sort_order,
    )
    if not item:
        raise HTTPException(status_code=404, detail="知识点不存在")
    return item


@router.delete("/knowledge-points/{point_id}")
async def knowledge_point_delete(point_id: str, user: dict = Depends(get_current_user)):
    if not await delete_knowledge_point(user["user_id"], point_id):
        raise HTTPException(status_code=404, detail="知识点不存在")
    return {"ok": True}


@router.get("/documents")
async def document_list(
    keyword: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    course_id: str | None = Query(default=None),
    chapter_id: str | None = Query(default=None),
    knowledge_point_id: str | None = Query(default=None),
    favorite: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {
        "items": await list_knowledge_documents(
            user["user_id"],
            keyword=keyword,
            subject=subject,
            course_id=course_id,
            chapter_id=chapter_id,
            knowledge_point_id=knowledge_point_id,
            favorite=favorite,
        )
    }


@router.get("/documents/{document_id}")
async def document_detail(document_id: str, user: dict = Depends(get_current_user)):
    item = await get_knowledge_document(user["user_id"], document_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识文档不存在")
    return item


@router.post("/documents")
async def document_create(req: KnowledgeDocumentRequest, user: dict = Depends(get_current_user)):
    item_id = await save_knowledge_document(
        owner_user_id=user["user_id"],
        title=req.title,
        subject=req.subject,
        course_id=req.course_id,
        chapter_id=req.chapter_id,
        knowledge_point_id=req.knowledge_point_id,
        filename=req.filename,
        content=req.content,
        summary=req.summary or _brief(req.content),
    )
    if req.favorite is not None:
        return await update_knowledge_document(user["user_id"], item_id, favorite=req.favorite)
    return await get_knowledge_document(user["user_id"], item_id)


@router.post("/documents/upload")
async def document_upload(
    file: UploadFile = File(...),
    subject: str = "Python",
    course_id: str | None = None,
    chapter_id: str | None = None,
    knowledge_point_id: str | None = None,
    user: dict = Depends(get_current_user),
):
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持 PDF、Word、Markdown 和文本文件")
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过 10MB 限制")
    if ext == ".pdf":
        text = _parse_pdf(content)
    elif ext in (".docx", ".doc"):
        text = _parse_docx(content)
    else:
        text = _parse_text(content)
    if not text.strip():
        raise HTTPException(status_code=400, detail="文档内容为空")
    title = filename.rsplit(".", 1)[0] or "知识文档"
    item_id = await save_knowledge_document(
        owner_user_id=user["user_id"],
        title=title,
        subject=subject,
        course_id=course_id,
        chapter_id=chapter_id,
        knowledge_point_id=knowledge_point_id,
        filename=filename,
        content=text.strip(),
        summary=_brief(text),
    )
    return await get_knowledge_document(user["user_id"], item_id)


@router.put("/documents/{document_id}")
async def document_update(document_id: str, req: KnowledgeDocumentRequest, user: dict = Depends(get_current_user)):
    item = await update_knowledge_document(
        user["user_id"],
        document_id,
        title=req.title,
        subject=req.subject,
        course_id=req.course_id,
        chapter_id=req.chapter_id,
        knowledge_point_id=req.knowledge_point_id,
        filename=req.filename,
        content=req.content,
        summary=req.summary,
        favorite=req.favorite,
    )
    if not item:
        raise HTTPException(status_code=404, detail="知识文档不存在")
    return item


@router.delete("/documents/{document_id}")
async def document_delete(document_id: str, user: dict = Depends(get_current_user)):
    if not await delete_knowledge_document(user["user_id"], document_id):
        raise HTTPException(status_code=404, detail="知识文档不存在")
    return {"ok": True}


@router.get("/linked")
async def linked_resources(
    knowledge_point_id: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {
        "question_sets": await list_question_sets(user["user_id"], keyword=None, limit=100)
        if not knowledge_point_id
        else [
            item
            for item in await list_question_sets(user["user_id"], keyword=None, limit=200)
            if item.get("knowledge_point_id") == knowledge_point_id
        ],
        "course_plans": await list_course_plans(user["user_id"], knowledge_point_id=knowledge_point_id, limit=100),
    }


@router.post("/generate/questions")
async def generate_questions_from_knowledge(req: GenerateFromKnowledgeRequest, user: dict = Depends(get_current_user)):
    context = await get_knowledge_context(user["user_id"], req.knowledge_point_id, req.course_id)
    point = await get_knowledge_point(user["user_id"], req.knowledge_point_id) if req.knowledge_point_id else None
    topic = req.topic or (point or {}).get("title", "")
    structured_llm = llm.with_structured_output(QuestionSet)
    prompt = f"""请基于以下教师知识库内容生成题目。

知识点：{topic}
参考资料：
{context or '暂无知识库文档，请根据知识点进行教学化生成。'}

要求：
- 科目：{req.subject}
- 题型：{req.question_type}
- 数量：{req.count}
- 难度：{req.difficulty}
- 输出结构化题目、选项、答案和解析。
"""
    result = await structured_llm.ainvoke(prompt)
    questions = [q.model_dump() for q in result.questions]
    item_id = await save_question_set(
        owner_user_id=user["user_id"],
        subject=result.subject or req.subject,
        topic=result.topic or topic,
        difficulty=req.difficulty,
        question_type=req.question_type,
        questions=questions,
        knowledge_point_id=req.knowledge_point_id,
    )
    return {"question_set_id": item_id, "questions": questions}


@router.post("/generate/course-plan")
async def generate_course_plan_from_knowledge(req: GenerateFromKnowledgeRequest, user: dict = Depends(get_current_user)):
    context = await get_knowledge_context(user["user_id"], req.knowledge_point_id, req.course_id)
    point = await get_knowledge_point(user["user_id"], req.knowledge_point_id) if req.knowledge_point_id else None
    topic = req.topic or (point or {}).get("title", "")
    structured_llm = llm.with_structured_output(CoursePlan)
    prompt = f"""请基于以下教师知识库内容生成课程方案。

知识点/主题：{topic}
参考资料：
{context or '暂无知识库文档，请根据教学经验生成。'}

课程信息：
- 科目：{req.subject}
- 目标受众：{req.target_audience or '普通学习者'}
- 课时：{req.duration or '45分钟'}
- 教学目标：{req.objectives or '围绕知识点完成理解与练习'}

请输出课程标题、教学目标、课程大纲、教学材料、评估方式和备注。
"""
    result = await structured_llm.ainvoke(prompt)
    content_lines = [f"# {result.title}", "", "## 教学目标"]
    content_lines += [f"- {item}" for item in result.objectives]
    content_lines += ["", "## 课程大纲"]
    content_lines += [f"{idx + 1}. {item}" for idx, item in enumerate(result.outline)]
    content_lines += ["", "## 教学材料"]
    content_lines += [f"- {item}" for item in result.materials]
    content_lines += ["", "## 评估方式", result.assessment]
    if result.notes:
        content_lines += ["", "## 备注", result.notes]
    plan = result.model_dump()
    item_id = await save_course_plan(
        owner_user_id=user["user_id"],
        subject=req.subject,
        topic=topic,
        target_audience=req.target_audience,
        duration=req.duration,
        plan=plan,
        content="\n".join(content_lines),
        knowledge_point_id=req.knowledge_point_id,
    )
    return {"course_plan_id": item_id, "plan": plan, "content": "\n".join(content_lines)}
