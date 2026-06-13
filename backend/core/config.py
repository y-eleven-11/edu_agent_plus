from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "智能教学助手"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # LLM
    OPENAI_API_KEY: str = "sk-your-api-key-here"
    OPENAI_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    LLM_MODEL: str = "qwen-plus"
    LLM_TEMPERATURE: float = 0.0

    # Embedding (DashScope)
    DASHSCOPE_API_KEY: str = ""
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    EMBEDDING_MODEL: str = "text-embedding-v3"

    # JWT
    JWT_SECRET: str = "change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    # Rate Limit
    RATE_LIMIT_RPM: int = 55

    # RAG
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # Checkpoint
    CHECKPOINT_DB: str = "./data/checkpoints.db"

    # MySQL business data store. LangGraph checkpoint still uses CHECKPOINT_DB.
    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "1234"
    MYSQL_DATABASE: str = "edu_agent_plus"
    MYSQL_CHARSET: str = "utf8mb4"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }

    @model_validator(mode="after")
    def fill_dashscope_key(self):
        if not self.DASHSCOPE_API_KEY:
            self.DASHSCOPE_API_KEY = self.OPENAI_API_KEY
        return self


settings = Settings()
