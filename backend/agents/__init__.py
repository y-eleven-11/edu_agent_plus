from agents.supervisor import SupervisorAgent
from agents.question_gen import QuestionGenAgent
from agents.answer_gen import AnswerGenAgent
from agents.course_design import CourseDesignAgent
from agents.grader import GraderAgent
from agents.review import ReviewAgent
from agents.chitchat import ChitchatAgent

# Agent注册表 - 新增Agent只需在此注册
AGENT_REGISTRY = {
    "supervisor": SupervisorAgent(),
    "question_gen": QuestionGenAgent(),
    "answer_gen": AnswerGenAgent(),
    "course_design": CourseDesignAgent(),
    "grader": GraderAgent(),
    "review": ReviewAgent(),
    "chitchat": ChitchatAgent(),
}


def get_agent(name: str):
    """根据名称获取Agent实例"""
    return AGENT_REGISTRY.get(name)
