from agents.base import BaseAgent
from graph.state import TeachingState
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

INTENT_PROMPT = """你是一个教学助手的意图识别模块。根据用户输入判断意图类别。

可选意图：
- generate_question: 出题（生成试题/练习题）
- generate_answer: 生成答案/解析
- course_design: 课程设计（教学计划/教案/大纲）
- grade_homework: 批改作业
- grade_exam: 批改试卷
- chitchat: 闲聊/问答/其他

示例：
- "生成3道Python选择题" → generate_question
- "帮我设计一份教学计划" → course_design
- "批改这份作业" → grade_homework
- "Python列表和元组的区别" → chitchat

请只输出意图名称，不要输出其他内容。

用户输入：{input}"""


class SupervisorAgent(BaseAgent):
    def __init__(self):
        super().__init__("supervisor", "意图识别")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        last_msg = state["messages"][-1].content

        # 检查是否有进行中的任务
        if state.get("current_task"):
            return {"intent": state["current_task"]}

        response = await self.llm.ainvoke(INTENT_PROMPT.format(input=last_msg))
        intent = response.content.strip().lower()

        valid_intents = [
            "generate_question",
            "generate_answer",
            "course_design",
            "grade_homework",
            "grade_exam",
            "chitchat",
        ]
        if intent not in valid_intents:
            intent = "chitchat"

        return {"intent": intent}
