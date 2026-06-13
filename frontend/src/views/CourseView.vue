<template>
  <div class="course-view">
    <el-row :gutter="20">
      <el-col :span="14">
        <el-card class="chat-card">
          <template #header>
            <span>课程设计对话</span>
          </template>
          <div ref="messagesRef" class="course-messages">
            <el-empty v-if="messages.length === 0" description="描述您的课程需求，AI将协助您设计" />
            <template v-else>
              <ChatMessage
                v-for="(msg, idx) in messages"
                :key="idx"
                :role="msg.role"
                :content="msg.content"
                :timestamp="msg.timestamp"
              />
              <div v-if="isStreaming" class="typing-indicator">
                <el-icon class="is-loading"><Loading /></el-icon>
                <span>助手正在思考...</span>
              </div>
            </template>
          </div>
          <div class="course-input">
            <el-input
              v-model="inputText"
              type="textarea"
              :rows="3"
              placeholder="输入课程主题或具体需求，按 Enter 发送"
              resize="none"
              :disabled="isStreaming"
              @keydown="handleKeydown"
            />
            <el-button
              type="primary"
              :disabled="!inputText.trim() || isStreaming"
              class="send-btn"
              @click="sendMessage"
            >
              <el-icon><Promotion /></el-icon>
            </el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :span="10">
          <el-card class="plan-card">
          <template #header>
            <span>课程方案</span>
          </template>

          <el-form :model="courseForm" label-position="top" class="course-form">
            <el-form-item label="科目">
              <el-input v-model="courseForm.subject" placeholder="例如：Python" />
            </el-form-item>
            <el-form-item label="目标受众">
              <el-input v-model="courseForm.target_audience" placeholder="例如：高一学生、零基础学员" />
            </el-form-item>
            <el-form-item label="课时">
              <el-input v-model="courseForm.duration" placeholder="例如：2课时、45分钟" />
            </el-form-item>
            <el-form-item label="教学目标">
              <el-input
                v-model="courseForm.objectives"
                type="textarea"
                :rows="3"
                placeholder="希望学生掌握什么、完成什么"
              />
            </el-form-item>
          </el-form>

          <!-- 文档上传区域 -->
          <div class="upload-section">
            <div v-if="!uploadedFile" class="upload-area">
              <el-upload
                :auto-upload="false"
                :show-file-list="false"
                accept=".pdf,.docx,.doc,.md"
                :on-change="handleFileSelect"
                drag
              >
                <el-icon size="32" class="upload-icon"><UploadFilled /></el-icon>
                <div class="upload-text">拖拽或点击上传参考文档</div>
                <div class="upload-hint">支持 PDF / Word / Markdown，最大 10MB</div>
              </el-upload>
            </div>
            <div v-else class="uploaded-file">
              <el-icon><Document /></el-icon>
              <span class="file-name">{{ uploadedFile.name }}</span>
              <span class="file-size">{{ formatSize(uploadedFile.size) }}</span>
              <el-button type="danger" text size="small" @click="removeFile">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>

          <div v-if="missingFields.length > 0" class="missing-section">
            <el-alert
              title="方案信息待补充"
              type="info"
              :closable="false"
            />
            <el-tag
              v-for="field in missingFields"
              :key="field"
              type="warning"
              class="missing-tag"
            >
              {{ field }}
            </el-tag>
          </div>

          <el-alert
            v-if="generatedNotice"
            :title="generatedNotice"
            type="success"
            :closable="false"
            class="generated-notice"
          />

          <el-empty v-else description="完成对话后将生成课程方案" />
        </el-card>
      </el-col>
    </el-row>

    <el-card class="history-card">
      <template #header>
        <span>最近课程方案</span>
      </template>
      <el-empty v-if="!history.length" :image-size="64" description="暂无课程方案" />
      <div v-else class="history-list">
        <button
          v-for="item in history.slice(0, 6)"
          :key="item.id"
          class="history-row"
          @click="openCourseDetail(item.id)"
        >
          <div>
            <strong>{{ item.title }}</strong>
            <span>{{ item.duration || '未填写课时' }} · {{ formatTime(item.updated_at) }}</span>
          </div>
          <div class="history-actions">
            <el-tag type="info" size="small">{{ item.subject }}</el-tag>
            <span>查看</span>
          </div>
        </button>
      </div>
    </el-card>

    <el-dialog
      v-model="detailDialogVisible"
      :title="courseDetail?.title || '课程方案详情'"
      width="820px"
      class="course-detail-dialog"
    >
      <div v-if="detailLoading" class="detail-loading">正在加载课程方案...</div>
      <template v-else-if="courseDetail">
        <div class="detail-toolbar">
          <div class="detail-meta">
            <el-tag>{{ courseDetail.subject }}</el-tag>
            <span>{{ courseDetail.target_audience || '未填写受众' }}</span>
            <span>{{ courseDetail.duration || '未填写课时' }}</span>
            <span>{{ formatTime(courseDetail.updated_at) }}</span>
          </div>
          <div class="detail-actions">
            <el-button size="small" @click="copyCourseMarkdown">复制全文</el-button>
            <el-button size="small" type="primary" @click="downloadCourseMarkdown">导出 MD</el-button>
          </div>
        </div>

        <div class="course-detail-content">
          <section v-if="normalizeList(courseDetail.objectives).length" class="plan-detail">
            <h4>教学目标</h4>
            <ul class="compact-list">
              <li v-for="item in normalizeList(courseDetail.objectives)" :key="item">{{ item }}</li>
            </ul>
          </section>
          <section v-if="normalizeList(courseDetail.outline).length" class="plan-detail">
            <h4>教学大纲</h4>
            <ol class="compact-list">
              <li v-for="item in normalizeList(courseDetail.outline)" :key="item">{{ item }}</li>
            </ol>
          </section>
          <section v-if="normalizeList(courseDetail.materials).length" class="plan-detail">
            <h4>教学材料</h4>
            <ul class="compact-list">
              <li v-for="item in normalizeList(courseDetail.materials)" :key="item">{{ item }}</li>
            </ul>
          </section>
          <section v-if="courseDetail.assessment" class="plan-detail">
            <h4>评估方式</h4>
            <MarkdownRenderer :content="courseDetail.assessment" />
          </section>
          <section v-if="courseDetail.notes" class="plan-detail">
            <h4>备注</h4>
            <MarkdownRenderer :content="courseDetail.notes" />
          </section>
          <section v-if="courseDetail.content" class="plan-detail">
            <h4>完整方案</h4>
            <MarkdownRenderer :content="courseDetail.content" />
          </section>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading, Promotion, UploadFilled, Document, Close } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { fetchSSE } from '@/utils/sse'
import { getCourseDetail, getCourseHistory, uploadDocument } from '@/api/course'
import ChatMessage from '@/components/ChatMessage.vue'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'

const userStore = useUserStore()
const messages = ref([])
const inputText = ref('')
const isStreaming = ref(false)
const messagesRef = ref(null)

const courseForm = reactive({
  subject: 'Python',
  target_audience: '',
  duration: '',
  objectives: '',
})
const plan = ref(null)
const planContent = ref('')
const missingFields = ref([])
const history = ref([])
const generatedNotice = ref('')
const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const courseDetail = ref(null)

// 文档上传相关
const uploadedFile = ref(null)
const documentContent = ref('')

function scrollToBottom() {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

watch(() => messages.value.length, scrollToBottom)
watch(() => isStreaming.value, scrollToBottom)

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || isStreaming.value) return
  if (!courseForm.subject.trim()) {
    ElMessage.warning('请填写科目')
    return
  }

  messages.value.push({ role: 'user', content: text, timestamp: Date.now() })
  inputText.value = ''
  isStreaming.value = true
  plan.value = null
  planContent.value = ''
  generatedNotice.value = ''
  messages.value.push({ role: 'assistant', content: '', timestamp: Date.now() })

  await fetchSSE('/api/course/design/stream', {
    body: {
      subject: courseForm.subject,
      topic: text,
      target_audience: courseForm.target_audience,
      duration: courseForm.duration,
      objectives: courseForm.objectives,
      document_content: documentContent.value || undefined
    },
    token: userStore.token,
    onMessage: (content) => {
      const last = messages.value[messages.value.length - 1]
      if (last) last.content += content
      scrollToBottom()
    },
    onDone: (data) => {
      isStreaming.value = false
      plan.value = null
      planContent.value = ''
      missingFields.value = data.missing_fields || []
      if (data.status === 'completed') {
        generatedNotice.value = '课程方案已生成，可在下方“最近课程方案”中点击查看详情。'
        ElMessage.success('课程方案已生成')
      }
      loadHistory()
    },
    onError: (msg) => {
      isStreaming.value = false
      ElMessage.error(msg || '对话出错')
      const last = messages.value[messages.value.length - 1]
      if (last) last.content += '\n\n[请求失败]'
    }
  })
}

function normalizeList(value) {
  if (Array.isArray(value)) return value
  if (!value) return []
  return String(value).split('\n').filter(Boolean)
}

async function openCourseDetail(id) {
  detailDialogVisible.value = true
  detailLoading.value = true
  courseDetail.value = null
  try {
    courseDetail.value = await getCourseDetail(id)
  } catch (err) {
    detailDialogVisible.value = false
    ElMessage.error(err.response?.data?.detail || err.message || '课程方案详情加载失败')
  } finally {
    detailLoading.value = false
  }
}

function buildCourseMarkdown() {
  if (!courseDetail.value) return ''
  const item = courseDetail.value
  const lines = [
    `# ${item.title || '课程方案详情'}`,
    '',
    `- 科目：${item.subject || '-'}`,
    `- 主题：${item.topic || '-'}`,
    `- 目标受众：${item.target_audience || '-'}`,
    `- 课时：${item.duration || '-'}`,
    `- 更新时间：${formatTime(item.updated_at) || '-'}`,
    '',
  ]

  appendListSection(lines, '教学目标', normalizeList(item.objectives), false)
  appendListSection(lines, '教学大纲', normalizeList(item.outline), true)
  appendListSection(lines, '教学材料', normalizeList(item.materials), false)

  if (item.assessment) {
    lines.push('## 评估方式', '', item.assessment, '')
  }
  if (item.notes) {
    lines.push('## 备注', '', item.notes, '')
  }
  if (item.content) {
    lines.push('## 完整方案', '', item.content, '')
  }

  return lines.join('\n').trim() + '\n'
}

function appendListSection(lines, title, items, ordered) {
  if (!items.length) return
  lines.push(`## ${title}`, '')
  items.forEach((item, index) => {
    lines.push(ordered ? `${index + 1}. ${item}` : `- ${item}`)
  })
  lines.push('')
}

async function copyCourseMarkdown() {
  const markdown = buildCourseMarkdown()
  if (!markdown) return
  try {
    await navigator.clipboard.writeText(markdown)
    ElMessage.success('课程方案已复制')
  } catch (err) {
    ElMessage.error('复制失败，请检查浏览器剪贴板权限')
  }
}

function downloadCourseMarkdown() {
  const markdown = buildCourseMarkdown()
  if (!markdown) return
  const filename = `${sanitizeFilename(courseDetail.value?.title || '课程方案详情')}.md`
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

function sanitizeFilename(value) {
  return String(value).trim().replace(/[\\/:*?"<>|]/g, '_') || '课程方案详情'
}

async function handleFileSelect(file) {
  const rawFile = file.raw
  if (!rawFile) return

  // 校验大小
  if (rawFile.size > 10 * 1024 * 1024) {
    ElMessage.error('文件大小超过10MB限制')
    return
  }

  try {
    const res = await uploadDocument(rawFile)
    uploadedFile.value = { name: rawFile.name, size: rawFile.size }
    documentContent.value = res.content
    ElMessage.success(`已解析文档：${res.word_count} 字`)
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '文档解析失败')
  }
}

function removeFile() {
  uploadedFile.value = null
  documentContent.value = ''
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

async function loadHistory() {
  try {
    const res = await getCourseHistory()
    history.value = res.items || []
  } catch (err) {
    console.warn('load course history failed:', err)
  }
}

function formatTime(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

onMounted(loadHistory)
</script>

<style scoped>
.course-view {
  padding-bottom: 20px;
}
.chat-card {
  border-radius: 12px;
}
.course-messages {
  height: calc(100vh - 340px);
  overflow-y: auto;
  background: #f8fafc;
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 12px;
}
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #64748b;
  font-size: 13px;
  padding: 8px 16px;
}
.course-input {
  display: flex;
  gap: 12px;
}
.course-input .el-textarea {
  flex: 1;
}
.send-btn {
  height: auto;
  width: 56px;
}
.plan-card {
  border-radius: 12px;
}
.course-form {
  margin-bottom: 16px;
}
.missing-section {
  margin-bottom: 16px;
}
.missing-tag {
  margin: 8px 8px 0 0;
}
.generated-notice {
  margin-top: 4px;
}
.plan-content h3 {
  margin: 0 0 16px;
  font-size: 18px;
  color: #1e293b;
}
.plan-detail {
  margin-top: 16px;
}
.plan-detail h4 {
  margin: 0 0 8px;
  font-size: 14px;
  color: #64748b;
  border-left: 4px solid #409eff;
  padding-left: 8px;
}
.compact-list {
  margin: 0;
  padding-left: 20px;
  line-height: 1.7;
}

/* 文档上传区域 */
.upload-section {
  margin-bottom: 16px;
}
.upload-area :deep(.el-upload-dragger) {
  padding: 16px;
  border-radius: 8px;
  border: 1.5px dashed #c0c4cc;
  transition: border-color 0.2s;
}
.upload-area :deep(.el-upload-dragger:hover) {
  border-color: var(--primary, #4f46e5);
}
.upload-icon {
  color: #909399;
  margin-bottom: 4px;
}
.upload-text {
  font-size: 14px;
  color: #606266;
  margin-bottom: 4px;
}
.upload-hint {
  font-size: 12px;
  color: #909399;
}
.uploaded-file {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  background: #f0f9eb;
  border: 1px solid #e1f3d8;
  border-radius: 8px;
}
.uploaded-file .el-icon {
  color: #67c23a;
  font-size: 18px;
}
.file-name {
  flex: 1;
  font-size: 13px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-size {
  font-size: 12px;
  color: #909399;
}
.history-card {
  margin-top: 18px;
}
.history-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.history-row {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: #fff;
  color: inherit;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}
.history-row:hover {
  transform: translateY(-1px);
  border-color: rgba(64, 158, 255, 0.45);
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.08);
}
.history-row > div {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.history-row strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.history-row span {
  color: var(--text-muted);
  font-size: 12px;
}
.history-actions {
  flex-shrink: 0;
  align-items: flex-end;
}
.history-actions span {
  color: var(--primary);
}
.detail-loading {
  padding: 32px 0;
  color: var(--text-muted);
  text-align: center;
}
.detail-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}
.detail-meta {
  min-width: 0;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--text-muted);
  font-size: 13px;
}
.detail-actions {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}
.course-detail-content {
  max-height: 58vh;
  overflow: auto;
  padding-right: 6px;
}

@media (max-width: 900px) {
  .history-list {
    grid-template-columns: 1fr;
  }
  .detail-toolbar {
    align-items: flex-start;
    flex-direction: column;
  }
  .detail-actions {
    width: 100%;
  }
  .detail-actions :deep(.el-button) {
    flex: 1;
  }
}
</style>
