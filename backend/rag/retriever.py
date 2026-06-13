"""
检索模块 - 提供同步和异步知识检索
"""
import logging
from langchain_community.vectorstores import Chroma
from rag.setup import get_vectorstore

logger = logging.getLogger(__name__)

DEFAULT_K = 3
DEFAULT_FETCH_K = 10


async def retrieve_knowledge(
    query: str,
    subject: str = "Python",
    k: int = DEFAULT_K,
    fetch_k: int = DEFAULT_FETCH_K,
) -> str:
    """
    异步检索知识库，使用MMR模式

    Args:
        query: 查询文本
        subject: 科目过滤
        k: 返回文档数
        fetch_k: MMR候选文档数

    Returns:
        检索到的知识文本（换行分隔）
    """
    try:
        vectorstore = get_vectorstore()

        # 使用MMR检索，兼顾相关性和多样性
        results = await vectorstore.amax_marginal_relevance_search(
            query=query,
            k=k,
            fetch_k=fetch_k,
            filter={"category": subject} if subject else None,
        )

        if not results:
            logger.warning(f"未检索到相关知识: query={query}, subject={subject}")
            return ""

        knowledge = "\n\n".join([doc.page_content for doc in results])
        logger.info(f"检索到 {len(results)} 条相关知识")
        return knowledge

    except Exception as e:
        logger.error(f"知识检索失败: {e}")
        return ""


def retrieve_knowledge_sync(
    query: str,
    subject: str = "Python",
    k: int = DEFAULT_K,
    fetch_k: int = DEFAULT_FETCH_K,
) -> str:
    """
    同步检索知识库，使用MMR模式

    Args:
        query: 查询文本
        subject: 科目过滤
        k: 返回文档数
        fetch_k: MMR候选文档数

    Returns:
        检索到的知识文本（换行分隔）
    """
    try:
        vectorstore = get_vectorstore()

        results = vectorstore.max_marginal_relevance_search(
            query=query,
            k=k,
            fetch_k=fetch_k,
            filter={"category": subject} if subject else None,
        )

        if not results:
            logger.warning(f"未检索到相关知识: query={query}, subject={subject}")
            return ""

        knowledge = "\n\n".join([doc.page_content for doc in results])
        logger.info(f"检索到 {len(results)} 条相关知识")
        return knowledge

    except Exception as e:
        logger.error(f"知识检索失败: {e}")
        return ""
