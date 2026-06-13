<template>
  <div :class="['message-item', role]">
    <div class="message-avatar">
      <el-avatar :size="36" :icon="role === 'user' ? UserFilled : ChatLineRound" />
    </div>
    <div class="message-body">
      <div class="message-header">
        <span class="role-name">{{ role === 'user' ? '我' : '助手' }}</span>
        <span v-if="timestamp" class="message-time">{{ formatTime(timestamp) }}</span>
      </div>
      <div class="message-content">
        <MarkdownRenderer :content="content" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { UserFilled, ChatLineRound } from '@element-plus/icons-vue'
import MarkdownRenderer from './MarkdownRenderer.vue'

const props = defineProps({
  role: { type: String, required: true },
  content: { type: String, default: '' },
  timestamp: { type: Number, default: 0 }
})

function formatTime(ts) {
  if (!ts) return ''
  const d = new Date(ts)
  return `${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}`
}
</script>

<style scoped>
.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: msgIn 0.3s ease;
}
@keyframes msgIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.message-item.user {
  flex-direction: row-reverse;
}
.message-item.user .message-body {
  align-items: flex-end;
}
.message-item.user .message-content {
  background: linear-gradient(135deg, #4f46e5, #6366f1);
  color: #fff;
  border-radius: 16px 16px 4px 16px;
}
.message-avatar :deep(.el-avatar) {
  box-shadow: var(--shadow-sm);
}
.message-item.user .message-avatar :deep(.el-avatar) {
  background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
}
.message-item:not(.user) .message-avatar :deep(.el-avatar) {
  background: linear-gradient(135deg, #06b6d4, #0891b2) !important;
}
.message-body {
  display: flex;
  flex-direction: column;
  max-width: 72%;
}
.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
  color: var(--text-muted);
}
.message-item.user .message-header {
  flex-direction: row-reverse;
}
.role-name {
  font-weight: 600;
  color: var(--text-secondary);
}
.message-time {
  color: var(--text-muted);
}
.message-content {
  background: var(--bg-card);
  padding: 14px 18px;
  border-radius: 16px 16px 16px 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  line-height: 1.7;
  word-break: break-word;
  font-size: 14px;
}
</style>
