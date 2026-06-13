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
    role: str = Field(default="teacher", pattern=r"^(teacher|admin)$", description="角色")
    full_name: str = Field(default="", max_length=100, description="姓名")


class UserCreateRequest(BaseModel):
    """管理员创建用户请求"""

    username: str = Field(..., min_length=2, max_length=32, description="用户名")
    password: str = Field(..., min_length=6, max_length=64, description="密码")
    role: str = Field(default="teacher", pattern=r"^(teacher|admin)$", description="角色")
    full_name: str = Field(default="", max_length=100, description="姓名")
    active: bool = Field(default=True, description="是否启用")


class UserUpdateRequest(BaseModel):
    """管理员更新用户请求"""

    username: Optional[str] = Field(None, min_length=2, max_length=32, description="用户名")
    password: Optional[str] = Field(None, min_length=6, max_length=64, description="密码")
    role: Optional[str] = Field(None, pattern=r"^(teacher|admin)$", description="角色")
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


class HomeworkGradeRequest(BaseModel):
    """批改作业请求"""

    subject: str = Field(default="Python", description="科目")
    question: str = Field(..., min_length=1, description="题目内容")
    student_answer: str = Field(..., min_length=1, description="学生答案")
    standard_answer: str = Field(default="", description="标准答案（可选）")
    thread_id: Optional[str] = Field(None, description="会话线程ID")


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


class ReviewActionRequest(BaseModel):
    """审核操作请求（interrupt续跑）"""

    thread_id: str = Field(..., description="会话线程ID")
    action: str = Field(..., pattern=r"^(approve|modify|reject)$", description="审核动作")
    new_score: Optional[int] = Field(None, ge=0, le=100, description="修改后的分数（action=modify时必填）")
    feedback: Optional[str] = Field(None, description="反馈意见")
