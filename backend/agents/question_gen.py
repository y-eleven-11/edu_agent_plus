from agents.base import BaseAgent
from graph.state import TeachingState
from models.schemas import QuestionSet
from rag.retriever import retrieve_knowledge
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

QUESTION_PROMPT = """你是一位出题专家。请根据以下知识内容出题。

参考知识：
{knowledge}

要求：
- 科目：{subject}
- 题型：选择题
- 数量：{count}
- 难度：{difficulty}

请严格按照结构化格式输出。"""


class QuestionGenAgent(BaseAgent):
    def __init__(self):
        super().__init__("question_gen", "智能出题")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        last_msg = state["messages"][-1].content

        # 从task_data或默认值获取参数
        task_data = state.get("task_data") or {}
        subject = task_data.get("subject", "Python")
        count = task_data.get("count", 3)
        difficulty = task_data.get("difficulty", "medium")
        topic = task_data.get("topic", "")

        # 检索知识
        query = f"{subject} {topic}" if topic else subject
        knowledge = await retrieve_knowledge(query, subject)

        # 结构化输出
        structured_llm = self.llm.with_structured_output(QuestionSet)
        prompt = QUESTION_PROMPT.format(
            knowledge=knowledge or "暂无参考知识，请根据通用知识出题。",
            subject=subject,
            count=count,
            difficulty=difficulty,
        )
        result = await structured_llm.ainvoke(prompt)

        # 格式化输出
        output_lines = [f"已生成 {len(result.questions)} 道{result.subject}题目\n"]
        for i, q in enumerate(result.questions, 1):
            output_lines.append(f"**第{i}题** [{q.difficulty}]")
            output_lines.append(f"{q.question}")
            for j, opt in enumerate(q.options):
                output_lines.append(f"  {chr(65+j)}. {opt}")
            output_lines.append(f"答案：{q.answer}")
            output_lines.append(f"解析：{q.explanation}\n")

        return {
            "messages": [AIMessage(content="\n".join(output_lines))],
            "task_data": {
                "questions": [q.model_dump() for q in result.questions],
                "subject": result.subject,
                "topic": result.topic,
            },
        }
