from fastapi import HTTPException


class AppException(HTTPException):
    """应用基础异常"""

    def __init__(self, status_code: int, detail: str, error_code: str = "APP_ERROR"):
        self.error_code = error_code
        super().__init__(status_code=status_code, detail=detail)


class AuthenticationError(AppException):
    """认证异常"""

    def __init__(self, detail: str = "认证失败"):
        super().__init__(status_code=401, detail=detail, error_code="AUTH_ERROR")


class PermissionDeniedError(AppException):
    """权限不足"""

    def __init__(self, detail: str = "权限不足"):
        super().__init__(status_code=403, detail=detail, error_code="PERMISSION_DENIED")


class NotFoundError(AppException):
    """资源未找到"""

    def __init__(self, detail: str = "资源未找到"):
        super().__init__(status_code=404, detail=detail, error_code="NOT_FOUND")


class RateLimitError(AppException):
    """限流异常"""

    def __init__(self, detail: str = "请求过于频繁，请稍后再试"):
        super().__init__(status_code=429, detail=detail, error_code="RATE_LIMIT")


class LLMError(AppException):
    """LLM调用异常"""

    def __init__(self, detail: str = "AI服务暂时不可用"):
        super().__init__(status_code=503, detail=detail, error_code="LLM_ERROR")


class RAGError(AppException):
    """RAG检索异常"""

    def __init__(self, detail: str = "知识库检索失败"):
        super().__init__(status_code=503, detail=detail, error_code="RAG_ERROR")
