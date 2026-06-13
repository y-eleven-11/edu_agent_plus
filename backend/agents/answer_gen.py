from agents.base import BaseAgent
from graph.state import TeachingState
from rag.retriever import retrieve_knowledge
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig

ANSWER_PROMPT = """你是一位答案生成专家。请根据题目和参考知识，生成详细的答案和解析。

参考知识：
{knowledge}

题目：
{question}

要求：
1. 给出明确、准确的答案
2. 提供详细的解析过程
3. 如有需要，补充相关知识点
4. 标注容易出错的地方"""


class AnswerGenAgent(BaseAgent):
    def __init__(self):
        super().__init__("answer_gen", "答案生成")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        last_msg = state["messages"][-1].content

        # 回溯消息历史寻找题目
        question_text = self._find_question(state)

        # 检索知识
        knowledge = await retrieve_knowledge(question_text or last_msg)

        prompt = ANSWER_PROMPT.format(
            knowledge=knowledge or "暂无参考知识，请根据通用知识作答。",
            question=question_text or last_msg,
        )

        response = await self.llm.ainvoke(prompt)

        return {"messages": [AIMessage(content=response.content)]}

    def _find_question(self, state: TeachingState) -> str:
        """从消息历史中回溯寻找最近的题目"""
        messages = state.get("messages", [])

        # 从后往前找，优先从task_data中获取
        task_data = state.get("task_data") or {}
        if task_data.get("questions"):
            questions = task_data["questions"]
            q_texts = []
            for i, q in enumerate(questions, 1):
                q_texts.append(f"第{i}题：{q.get('question', '')}")
            return "\n".join(q_texts)

        # 回溯消息找题目
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                content = msg.content
                # 简单启发式：如果消息中包含题目关键词
                if any(kw in content for kw in ["题", "题目", "问题", "question"]):
                    return content

        return ""
