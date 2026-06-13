from agents.base import BaseAgent
from graph.state import TeachingState
from langchain_core.runnables import RunnableConfig

SYSTEM_PROMPT = "你是一个智能教学助手，擅长回答各类学习问题，语言亲切自然。请根据对话历史回答用户问题。"


class ChitchatAgent(BaseAgent):
    def __init__(self):
        super().__init__("chitchat", "闲聊问答")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        from langchain_core.messages import SystemMessage

        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        response = await self.llm.ainvoke(messages, config=config)
        return {"messages": [response]}
