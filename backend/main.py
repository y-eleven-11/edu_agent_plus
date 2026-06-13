import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import settings
from api.middleware import RateLimitMiddleware, LoggingMiddleware
from api.routes import auth, admin, chat, question, homework, course, resources, assignments, collaboration
from rag.setup import init_vectorstore
from data.conversations import init_db as init_conversations_db
from data.product_objects import init_db as init_product_db

# 日志配置
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期 - 启动时初始化"""
    # 初始化向量库
    logging.info("正在初始化向量库...")
    init_vectorstore()
    logging.info("向量库初始化完成")

    # 初始化会话元数据库
    logging.info("正在初始化会话数据库...")
    await init_conversations_db()
    logging.info("会话数据库初始化完成")

    # 初始化产品对象数据库
    logging.info("正在初始化产品对象数据库...")
    await init_product_db()
    logging.info("产品对象数据库初始化完成")

    # 初始化图实例
    from api.deps import get_graph

    await get_graph()
    logging.info("图实例初始化完成")

    yield

    # 清理资源
    logging.info("应用关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 限流中间件
app.add_middleware(RateLimitMiddleware)

# 日志中间件
app.add_middleware(LoggingMiddleware)

# 路由注册
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(chat.router)
app.include_router(question.router)
app.include_router(homework.router)
app.include_router(course.router)
app.include_router(resources.router)
app.include_router(assignments.router)
app.include_router(collaboration.router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": settings.APP_VERSION}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.DEBUG,
    )
