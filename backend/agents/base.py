from abc import ABC, abstractmethod
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from graph.state import TeachingState
from core.llm_factory import LLMFactory
import logging


class BaseAgent(ABC):
    """Agent基类 - 提供通用模板"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.llm = LLMFactory.get_llm()
        self.logger = logging.getLogger(f"agent.{name}")

    @abstractmethod
    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        """子类实现核心处理逻辑"""
        pass

    async def __call__(self, state: TeachingState, config: RunnableConfig = None) -> dict:
        """节点调用入口，提供统一的错误处理和日志"""
        self.logger.info(f"[{self.name}] 开始处理")
        try:
            result = await self.process(state, config or {})
            self.logger.info(f"[{self.name}] 处理完成")
            return result
        except Exception as e:
            self.logger.error(f"[{self.name}] 处理失败: {e}")
            return {
                "messages": [AIMessage(content=f"抱歉，{self.description}处理时遇到了问题：{str(e)}")]
            }
