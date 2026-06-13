from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """对话请求"""

    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")
    thread_id: Optional[str] = Field(None, description="会话线程ID")


class LoginRequest(BaseModel):
    """登录请求"""

    username: str = Field(..., min_length=2, max_length=32, description="用户名")
    password: str = Field(..., min_length=6, max_length=64, description="密码")


class RegisterRequest(BaseModel):
    """注册请求"""

    username: str = Field(..., min_length=2, max_length=32, description="用户名")
    password: str = Field(..., min_length=6, max_length=64, description="密码")
    role: str = Field(default="teacher", pattern=r"^(teacher|admin|student)$", description="角色")
    full_name: str = Field(default="", max_length=100, description="姓名")


class UserCreateRequest(BaseModel):
    """管理员创建用户请求"""

    username: str = Field(..., min_length=2, max_length=32, description="用户名")
    password: str = Field(..., min_length=6, max_length=64, description="密码")
    role: str = Field(default="teacher", pattern=r"^(teacher|admin|student)$", description="角色")
    full_name: str = Field(default="", max_length=100, description="姓名")
    active: bool = Field(default=True, description="是否启用")


class UserUpdateRequest(BaseModel):
    """管理员更新用户请求"""

    username: Optional[str] = Field(None, min_length=2, max_length=32, description="用户名")
    password: Optional[str] = Field(None, min_length=6, max_length=64, description="密码")
    role: Optional[str] = Field(None, pattern=r"^(teacher|admin|student)$", description="角色")
    full_name: Optional[str] = Field(None, max_length=100, description="姓名")
    active: Optional[bool] = Field(None, description="是否启用")


class QuestionRequest(BaseModel):
    """出题请求"""

    subject: str = Field(default="Python", description="科目")
    topic: str = Field(default="", description="主题/知识点")
    count: int = Field(default=3, ge=1, le=10, description="题目数量")
    difficulty: str = Field(default="medium", pattern=r"^(easy|medium|hard)$", description="难度")
    question_type: str = Field(
        default="choice",
        pattern=r"^(choice|single_choice|multiple_choice|fill_blank|essay|short_answer|mixed)$",
        description="题型",
    )
    knowledge_point_id: Optional[str] = Field(None, description="关联知识点ID")


class QuestionSetUpdateRequest(BaseModel):
    """题集更新请求"""

    title: Optional[str] = Field(None, min_length=1, max_length=120)
    subject: Optional[str] = Field(None, min_length=1, max_length=50)
    topic: Optional[str] = Field(None, max_length=120)
    difficulty: Optional[str] = Field(None, pattern=r"^(easy|medium|hard)$")
    question_type: Optional[str] = Field(
        None,
        pattern=r"^(choice|single_choice|multiple_choice|fill_blank|essay|short_answer|mixed)$",
    )
    questions: Optional[list[dict]] = None
    favorite: Optional[bool] = None
    knowledge_point_id: Optional[str] = None


class HomeworkGradeRequest(BaseModel):
    """批改作业请求"""

    subject: str = Field(default="Python", description="科目")
    question: str = Field(..., min_length=1, description="题目内容")
    student_answer: str = Field(..., min_length=1, description="学生答案")
    standard_answer: str = Field(default="", description="标准答案（可选）")
    thread_id: Optional[str] = Field(None, description="会话线程ID")


class SubmissionUpdateRequest(BaseModel):
    """批改记录更新请求"""

    title: Optional[str] = Field(None, min_length=1, max_length=120)
    subject: Optional[str] = Field(None, min_length=1, max_length=50)
    question: Optional[str] = None
    content: Optional[str] = None
    standard_answer: Optional[str] = None
    status: Optional[str] = Field(None, pattern=r"^(pending|graded|review_required|reviewed)$")
    total_score: Optional[int] = Field(None, ge=0, le=100)
    confidence: Optional[float] = Field(None, ge=0, le=1)
    feedback: Optional[str] = None
    rubric_items: Optional[list[dict]] = None
    suggestions: Optional[list[str]] = None
    favorite: Optional[bool] = None


class ExamGradeRequest(BaseModel):
    """批改试卷请求"""

    subject: str = Field(default="Python", description="科目")
    questions: list[dict] = Field(..., min_length=1, description="题目列表")
    student_answers: list[str] = Field(..., min_length=1, description="学生答案列表")
    thread_id: Optional[str] = Field(None, description="会话线程ID")


class CourseDesignRequest(BaseModel):
    """课程设计请求"""

    subject: str = Field(default="Python", description="科目")
    topic: str = Field(default="", description="主题")
    target_audience: str = Field(default="", description="目标受众")
    duration: str = Field(default="", description="课时")
    objectives: str = Field(default="", description="教学目标")
    document_content: Optional[str] = Field(None, description="上传文档的内容")
    thread_id: Optional[str] = Field(None, description="会话线程ID")
    knowledge_point_id: Optional[str] = Field(None, description="关联知识点ID")


class CoursePlanUpdateRequest(BaseModel):
    """课程方案更新请求"""

    title: Optional[str] = Field(None, min_length=1, max_length=120)
    subject: Optional[str] = Field(None, min_length=1, max_length=50)
    topic: Optional[str] = Field(None, max_length=120)
    target_audience: Optional[str] = None
    duration: Optional[str] = None
    objectives: Optional[list[str]] = None
    outline: Optional[list[str]] = None
    materials: Optional[list[str]] = None
    assessment: Optional[str] = None
    notes: Optional[str] = None
    content: Optional[str] = None
    favorite: Optional[bool] = None
    knowledge_point_id: Optional[str] = None


class ResourceCourseRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    subject: str = Field(default="Python", min_length=1, max_length=50)
    description: str = Field(default="", max_length=1000)
    favorite: Optional[bool] = None


class ResourceChapterRequest(BaseModel):
    course_id: str
    title: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    sort_order: int = Field(default=0, ge=0)


class KnowledgePointRequest(BaseModel):
    course_id: str
    chapter_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    tags: list[str] = Field(default_factory=list)
    sort_order: int = Field(default=0, ge=0)


class KnowledgeDocumentRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    subject: str = Field(default="Python", min_length=1, max_length=50)
    course_id: Optional[str] = None
    chapter_id: Optional[str] = None
    knowledge_point_id: Optional[str] = None
    filename: str = Field(default="", max_length=200)
    content: str = Field(default="")
    summary: str = Field(default="", max_length=4000)
    favorite: Optional[bool] = None


class GenerateFromKnowledgeRequest(BaseModel):
    knowledge_point_id: Optional[str] = None
    course_id: Optional[str] = None
    subject: str = Field(default="Python")
    topic: str = Field(default="")
    count: int = Field(default=5, ge=1, le=10)
    difficulty: str = Field(default="medium", pattern=r"^(easy|medium|hard)$")
    question_type: str = Field(default="choice")
    target_audience: str = Field(default="")
    duration: str = Field(default="")
    objectives: str = Field(default="")


class TeachingAssignmentRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    subject: str = Field(default="Python", min_length=1, max_length=50)
    question: str = Field(..., min_length=1)
    standard_answer: str = Field(default="")
    knowledge_point_id: Optional[str] = None
    due_at: str = Field(default="")
    status: str = Field(default="draft", pattern=r"^(draft|published|grading|completed)$")


class AssignmentSubmissionImportRequest(BaseModel):
    items: list[dict] = Field(default_factory=list)
    csv_text: str = Field(default="")


class AssignmentSubmissionReviewRequest(BaseModel):
    total_score: Optional[int] = Field(None, ge=0, le=100)
    feedback: Optional[str] = None
    rubric_items: Optional[list[dict]] = None
    suggestions: Optional[list[str]] = None
    review_feedback: str = Field(default="")
    status: str = Field(default="reviewed", pattern=r"^(graded|review_required|reviewed)$")


class ClassGroupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    subject: str = Field(default="", max_length=50)
    grade: str = Field(default="", max_length=50)
    description: str = Field(default="", max_length=1000)
    active: Optional[bool] = None


class ClassStudentRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=32)
    password: str = Field(default="student123", min_length=6, max_length=64)
    student_name: str = Field(..., min_length=1, max_length=100)
    student_identifier: str = Field(default="", max_length=50)


class ClassStudentUpdateRequest(BaseModel):
    student_name: Optional[str] = Field(None, min_length=1, max_length=100)
    student_identifier: Optional[str] = Field(None, max_length=50)
    password: Optional[str] = Field(None, min_length=6, max_length=64)
    active: Optional[bool] = None


class PublishAssignmentRequest(BaseModel):
    assignment_id: str


class StudentSubmissionRequest(BaseModel):
    answer: str = Field(..., min_length=1)


class ReviewActionRequest(BaseModel):
    """审核操作请求（interrupt续跑）"""

    thread_id: str = Field(..., description="会话线程ID")
    action: str = Field(..., pattern=r"^(approve|modify|reject)$", description="审核动作")
    new_score: Optional[int] = Field(None, ge=0, le=100, description="修改后的分数（action=modify时必填）")
    feedback: Optional[str] = Field(None, description="反馈意见")
