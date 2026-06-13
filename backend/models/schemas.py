from pydantic import BaseModel, Field
from typing import Literal, Optional


class RubricItem(BaseModel):
    dimension: str = Field(description="评分维度")
    score: int = Field(ge=0, le=100)
    feedback: str


class HomeworkScore(BaseModel):
    total_score: int = Field(ge=0, le=100)
    rubric_items: list[RubricItem]
    overall_feedback: str
    confidence: float = Field(ge=0, le=1)
    suggestions: list[str]


class ChoiceQuestion(BaseModel):
    question: str
    options: list[str]
    answer: str
    explanation: str
    difficulty: Literal["easy", "medium", "hard"]


class QuestionSet(BaseModel):
    questions: list[ChoiceQuestion]
    subject: str
    topic: str


class ExamQuestionScore(BaseModel):
    question_index: int
    score: int = Field(ge=0, le=100)
    feedback: str


class ExamReport(BaseModel):
    total_score: int = Field(ge=0, le=100)
    question_scores: list[ExamQuestionScore]
    overall_feedback: str
    confidence: float = Field(ge=0, le=1)


class CoursePlan(BaseModel):
    title: str = Field(description="课程标题")
    objectives: list[str] = Field(description="教学目标")
    outline: list[str] = Field(description="课程大纲")
    materials: list[str] = Field(description="教学材料")
    assessment: str = Field(description="评估方式")
    notes: str = Field(default="", description="备注")
