from agents.base import BaseAgent
from graph.state import TeachingState
from langgraph.types import interrupt
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig


class ReviewAgent(BaseAgent):
    def __init__(self):
        super().__init__("review", "人工审核")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        task_data = state.get("task_data") or {}
        confidence = task_data.get("confidence", 1.0)

        if confidence < 0.7:
            # 触发人工审核
            decision = interrupt({
                "type": "review_request",
                "score": task_data,
                "message": f"置信度 {confidence:.2f}，请教师审核",
            })

            action = decision.get("action", "approve")
            if action == "approve":
                return {"messages": [AIMessage(content="教师已确认评分结果")]}
            elif action == "modify":
                new_score = decision.get("new_score", task_data.get("total_score"))
                return {"messages": [AIMessage(content=f"教师修改评分为：{new_score}")]}
            else:
                return {"messages": [AIMessage(content="教师驳回，要求重新批改")]}

        return {"messages": [AIMessage(content="置信度足够，自动通过审核")]}
