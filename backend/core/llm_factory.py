from langchain_openai import ChatOpenAI
from langchain_community.embeddings import DashScopeEmbeddings
from core.config import settings


class LLMFactory:
    """LLM工厂 - 支持多模型切换"""

    _instances: dict = {}

    @classmethod
    def get_llm(cls, model: str = None, temperature: float = None) -> ChatOpenAI:
        model = model or settings.LLM_MODEL
        temperature = temperature if temperature is not None else settings.LLM_TEMPERATURE
        key = f"{model}_{temperature}"
        if key not in cls._instances:
            cls._instances[key] = ChatOpenAI(
                model=model,
                temperature=temperature,
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
            )
        return cls._instances[key]

    @classmethod
    def get_embeddings(cls, model: str = None) -> DashScopeEmbeddings:
        model = model or settings.EMBEDDING_MODEL
        if f"emb_{model}" not in cls._instances:
            cls._instances[f"emb_{model}"] = DashScopeEmbeddings(
                model=model,
                dashscope_api_key=settings.DASHSCOPE_API_KEY,
            )
        return cls._instances[f"emb_{model}"]


llm = LLMFactory.get_llm()
embeddings = LLMFactory.get_embeddings()
