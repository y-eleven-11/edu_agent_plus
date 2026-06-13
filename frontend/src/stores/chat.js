import { defineStore } from 'pinia'
import { ref } from 'vue'
import { listConversations, getMessages, deleteConversation } from '@/api/chat'

export const useChatStore = defineStore('chat', () => {
  // 当前对话的本地消息
  const messages = ref([])
  // 当前会话 thread_id（首次发完消息后从 SSE done 事件写入）
  const threadId = ref('')
  const isStreaming = ref(false)

  // 侧栏：当前用户的会话列表
  const conversations = ref([])   // [{ thread_id, title, created_at, updated_at }]
  const loadingList = ref(false)

  function addMessage(role, content) {
    messages.value.push({ role, content, timestamp: Date.now() })
  }

  function appendToLast(text) {
    const last = messages.value[messages.value.length - 1]
    if (last) last.content += text
  }

  function clearMessages() {
    messages.value = []
    threadId.value = ''
  }

  // 截断首条消息作为侧栏标题
  function _truncate(s, n = 20) {
    const t = (s || '').trim().replace(/\n/g, ' ')
    return t.length <= n ? t : t.slice(0, n) + '...'
  }

  async function loadConversations() {
    loadingList.value = true
    try {
      const data = await listConversations()
      conversations.value = data?.items || []
    } finally {
      loadingList.value = false
    }
  }

  async function selectConversation(tid) {
    if (isStreaming.value) return
    if (threadId.value === tid) return
    threadId.value = tid
    messages.value = []
    const data = await getMessages(tid)
    for (const m of (data?.messages || [])) {
      // 重载历史时没有原始时间戳，timestamp=0 让 ChatMessage 隐藏时间
      messages.value.push({ role: m.role, content: m.content, timestamp: 0 })
    }
  }

  async function removeConversation(tid) {
    await deleteConversation(tid)
    conversations.value = conversations.value.filter(c => c.thread_id !== tid)
    if (threadId.value === tid) clearMessages()
  }

  function registerNewConversation(tid, firstMessage) {
    if (conversations.value.some(c => c.thread_id === tid)) return
    const now = new Date().toISOString()
    conversations.value.unshift({
      thread_id: tid,
      title: _truncate(firstMessage),
      created_at: now,
      updated_at: now,
    })
  }

  return {
    messages, threadId, isStreaming, conversations, loadingList,
    addMessage, appendToLast, clearMessages,
    loadConversations, selectConversation, removeConversation, registerNewConversation,
  }
})
