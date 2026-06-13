"""
对话路由 - SSE流式 + 非流式 + 会话列表/详情/删除
"""
import json
import uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage, AIMessageChunk
from api.deps import get_current_user, get_graph, get_checkpointer
from data.conversations import (
    create_conversation,
    list_conversations,
    get_conversation,
    delete_conversation,
    touch_conversation,
)
from models.request import ChatRequest
from models.response import (
    ChatResponse,
    ConversationListResponse,
    MessageListResponse,
    MessageItem,
)

router = APIRouter(prefix="/api/chat", tags=["对话"])


# LangGraph BaseMessage 子类名 → 前端 role 的映射
_ROLE_BY_MSG_CLASS = {
    "HumanMessage": "user",
    "AIMessage": "assistant",
    "AIMessageChunk": "assistant",
    "ToolMessage": "tool",
    "SystemMessage": "system",
}


@router.post("/stream")
async def chat_stream(
    req: ChatRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """SSE流式对话——首次会话（无 thread_id）自动落库到 conversations 表。"""
    is_new = not req.thread_id
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    # 权限检查：客户端发来的 thread_id 必须归属当前用户；首次会话直接创建记录
    if is_new:
        await create_conversation(user["user_id"], thread_id, req.message)
    else:
        owned = await get_conversation(user["user_id"], thread_id)
        if not owned:
            # 拒绝用陌生 thread_id 续聊，防止越权复用他人会话
            raise HTTPException(status_code=403, detail="无权访问该会话")
        await touch_conversation(user["user_id"], thread_id)

    async def event_generator():
        try:
            async for msg, metadata in graph.astream(
                {"messages": [HumanMessage(content=req.message)]},
                config=config,
                stream_mode="messages",
            ):
                # 只流式输出非supervisor节点的AI消息片段
                node = metadata.get("langgraph_node", "")
                if node == "supervisor":
                    continue
                if isinstance(msg, AIMessageChunk) and msg.content:
                    yield f"data: {json.dumps({'type': 'token', 'content': msg.content}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'thread_id': thread_id})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post("", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """非流式对话"""
    is_new = not req.thread_id
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    if is_new:
        await create_conversation(user["user_id"], thread_id, req.message)
    else:
        owned = await get_conversation(user["user_id"], thread_id)
        if not owned:
            raise HTTPException(status_code=403, detail="无权访问该会话")
        await touch_conversation(user["user_id"], thread_id)

    result = await graph.ainvoke(
        {"messages": [HumanMessage(content=req.message)]}, config=config
    )
    last_msg = result["messages"][-1]
    return ChatResponse(content=last_msg.content, thread_id=thread_id)


@router.get("/conversations", response_model=ConversationListResponse)
async def list_my_conversations(user: dict = Depends(get_current_user)):
    """查询当前用户的会话列表，按 updated_at 倒序。"""
    items = await list_conversations(user["user_id"])
    return ConversationListResponse(items=items)


@router.get("/conversations/{thread_id}/messages", response_model=MessageListResponse)
async def get_my_messages(
    thread_id: str,
    user: dict = Depends(get_current_user),
    graph=Depends(get_graph),
):
    """查询指定会话的对话历史详情（从 LangGraph checkpoint 读取）。"""
    if not await get_conversation(user["user_id"], thread_id):
        raise HTTPException(status_code=404, detail="会话不存在")

    state = await graph.aget_state({"configurable": {"thread_id": thread_id}})
    raw_messages = []
    if state is not None and state.values:
        raw_messages = state.values.get("messages") or []

    items = [
        MessageItem(
            role=_ROLE_BY_MSG_CLASS.get(type(m).__name__, "assistant"),
            content=m.content if isinstance(m.content, str) else str(m.content),
            type=type(m).__name__,
        )
        for m in raw_messages
    ]
    return MessageListResponse(thread_id=thread_id, messages=items)


@router.delete("/conversations/{thread_id}")
async def delete_my_conversation(
    thread_id: str,
    user: dict = Depends(get_current_user),
    checkpointer=Depends(get_checkpointer),
):
    """删除会话：清 conversations 表记录 + LangGraph checkpoint state。"""
    if not await get_conversation(user["user_id"], thread_id):
        raise HTTPException(status_code=404, detail="会话不存在")

    await delete_conversation(user["user_id"], thread_id)
    await checkpointer.adelete_thread(thread_id)
    return {"ok": True}
