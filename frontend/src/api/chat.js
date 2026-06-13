import api from './index'

// 非流式对话（POST /chat）兼容入口
export function sendMessage(data) {
  return api.post('/chat', data)
}

// 列出当前用户的所有会话
export function listConversations() {
  return api.get('/chat/conversations')
}

// 查询指定会话的消息历史
export function getMessages(threadId) {
  return api.get(`/chat/conversations/${threadId}/messages`)
}

// 删除指定会话（同时清 LangGraph state）
export function deleteConversation(threadId) {
  return api.delete(`/chat/conversations/${threadId}`)
}
