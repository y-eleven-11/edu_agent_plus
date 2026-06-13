<template>
  <div class="chat-view">
    <!-- 左侧历史侧栏 -->
    <aside class="chat-sidebar">
      <el-button
        type="primary"
        :icon="Plus"
        class="new-btn"
        :disabled="chatStore.isStreaming"
        @click="startNew"
      >
        开启新会话
      </el-button>
      <div class="history-title">历史记录</div>
      <div v-if="chatStore.loadingList" class="empty-tip">加载中…</div>
      <el-empty
        v-else-if="!chatStore.conversations.length"
        :image-size="60"
        description="暂无历史"
      />
      <ul v-else class="history-list">
        <li
          v-for="c in chatStore.conversations"
          :key="c.thread_id"
          :class="['history-item', { active: chatStore.threadId === c.thread_id }]"
          @click="selectOne(c.thread_id)"
        >
          <el-icon class="item-icon"><ChatDotRound /></el-icon>
          <span class="item-title" :title="c.title">{{ c.title }}</span>
          <el-icon
            class="item-del"
            :title="'删除该会话'"
            @click.stop="removeOne(c.thread_id)"
          ><Delete /></el-icon>
        </li>
      </ul>
    </aside>

    <!-- 右侧对话主区 -->
    <section class="chat-main">
      <div ref="messagesRef" class="chat-messages">
        <el-empty
          v-if="!chatStore.messages.length"
          description="选择历史记录或开启一段新会话"
        />
        <template v-else>
          <ChatMessage
            v-for="(msg, idx) in chatStore.messages"
            :key="idx"
            :role="msg.role"
            :content="msg.content"
            :timestamp="msg.timestamp"
          />
          <div v-if="chatStore.isStreaming" class="typing-indicator">
            <el-icon class="is-loading"><Loading /></el-icon>
            <span>助手正在输入...</span>
          </div>
        </template>
      </div>

      <div class="chat-input-area">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="3"
          placeholder="输入消息，按 Enter 发送，Shift+Enter 换行"
          resize="none"
          :disabled="chatStore.isStreaming"
          @keydown="handleKeydown"
        />
        <el-button
          type="primary"
          :disabled="!inputText.trim() || chatStore.isStreaming"
          class="send-btn"
          @click="sendMessage"
        >
          <el-icon><Promotion /></el-icon>
        </el-button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, nextTick, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, Loading, Promotion, ChatDotRound } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'
import { fetchSSE } from '@/utils/sse'
import ChatMessage from '@/components/ChatMessage.vue'

const chatStore = useChatStore()
const userStore = useUserStore()
const inputText = ref('')
const messagesRef = ref(null)

function scrollToBottom() {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

watch(() => chatStore.messages.length, scrollToBottom)
watch(() => chatStore.isStreaming, scrollToBottom)

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

function startNew() {
  if (chatStore.isStreaming) return
  chatStore.clearMessages()
  ElMessage.success('已开启新会话')
}

async function selectOne(tid) {
  try {
    await chatStore.selectConversation(tid)
    scrollToBottom()
  } catch (err) {
    ElMessage.error(err?.message || '加载历史失败')
  }
}

async function removeOne(tid) {
  if (chatStore.isStreaming) {
    ElMessage.warning('正在生成回复中，请稍后再删')
    return
  }
  try {
    await ElMessageBox.confirm('确定删除该会话？删除后无法恢复', '提示', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  try {
    await chatStore.removeConversation(tid)
    ElMessage.success('已删除')
  } catch (err) {
    ElMessage.error(err?.message || '删除失败')
  }
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || chatStore.isStreaming) return

  // 续聊已有会话时，刷新 updated_at（仅本地排序；后端 stream 也会 touch）
  const existingTid = chatStore.threadId

  chatStore.addMessage('user', text)
  inputText.value = ''
  chatStore.isStreaming = true
  chatStore.addMessage('assistant', '')

  await fetchSSE('/api/chat/stream', {
    body: {
      message: text,
      thread_id: existingTid || undefined,
    },
    token: userStore.token,
    onMessage: (content) => {
      chatStore.appendToLast(content)
      scrollToBottom()
    },
    onDone: (data) => {
      chatStore.isStreaming = false
      const tid = data.thread_id
      if (tid) {
        chatStore.threadId = tid
        if (!existingTid) {
          // 全新会话：本地插入一条（首条消息截断 20 字作为标题），再异步拉一次以拿到后端时间
          chatStore.registerNewConversation(tid, text)
        }
        chatStore.loadConversations()
      }
    },
    onError: (msg) => {
      chatStore.isStreaming = false
      ElMessage.error(msg || '对话出错')
      chatStore.appendToLast('\n\n[发送失败]')
    },
  })
}

onMounted(() => {
  chatStore.loadConversations()
})
</script>

<style scoped>
.chat-view {
  display: flex;
  height: calc(100vh - 120px);
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}

/* ===== 左侧历史侧栏 ===== */
.chat-sidebar {
  width: 260px;
  flex-shrink: 0;
  border-right: 1px solid var(--border-color);
  background: rgba(248, 250, 252, 0.5);
  display: flex;
  flex-direction: column;
  padding: 16px 12px;
}
.new-btn {
  width: 100%;
  margin-bottom: 14px;
  border-radius: var(--radius-sm);
}
.history-title {
  font-size: 12px;
  color: var(--text-muted);
  font-weight: 600;
  letter-spacing: 0.5px;
  padding: 0 6px 8px;
}
.empty-tip {
  font-size: 13px;
  color: var(--text-muted);
  text-align: center;
  padding: 16px 0;
}
.history-list {
  list-style: none;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  flex: 1;
}
.history-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 10px 10px 14px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 13px;
  margin-bottom: 2px;
  transition: background 0.15s;
  border-left: 3px solid transparent;
}
.history-item:hover {
  background: rgba(79, 70, 229, 0.06);
}
.history-item.active {
  background: rgba(79, 70, 229, 0.1);
  color: var(--primary);
  font-weight: 500;
  border-left-color: var(--primary);
}
.item-icon {
  font-size: 15px;
  flex-shrink: 0;
}
.item-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.item-del {
  font-size: 14px;
  color: var(--text-muted);
  padding: 4px;
  border-radius: 4px;
  opacity: 0;
  transition: opacity 0.15s, color 0.15s, background 0.15s;
  flex-shrink: 0;
}
.history-item:hover .item-del,
.history-item.active .item-del {
  opacity: 1;
}
.item-del:hover {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.1);
}

/* ===== 右侧主区 ===== */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.chat-messages {
  flex: 1;
  padding: 24px 20px;
  overflow-y: auto;
  background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
}
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--primary);
  font-size: 13px;
  padding: 12px 16px;
  background: rgba(79, 70, 229, 0.05);
  border-radius: var(--radius-sm);
  margin-top: 8px;
}
.chat-input-area {
  display: flex;
  gap: 12px;
  padding: 16px 20px;
  border-top: 1px solid var(--border-color);
  background: var(--bg-card);
}
.chat-input-area .el-textarea {
  flex: 1;
}
.chat-input-area :deep(.el-textarea__inner) {
  border-radius: var(--radius-sm);
  border-color: var(--border-color);
  box-shadow: none;
  transition: border-color 0.2s;
}
.chat-input-area :deep(.el-textarea__inner:focus) {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.1);
}
.send-btn {
  height: auto;
  width: 52px;
  border-radius: var(--radius-sm);
  background: linear-gradient(135deg, var(--primary), var(--primary-dark)) !important;
  border: none !important;
  transition: all 0.2s;
}
.send-btn:hover:not(:disabled) {
  transform: scale(1.05);
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
}
</style>
