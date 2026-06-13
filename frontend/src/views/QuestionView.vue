<template>
  <div class="question-view">
    <el-card class="config-card">
      <template #header>
        <span>出题配置</span>
      </template>
      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="科目">
              <el-select v-model="form.subject" placeholder="选择科目">
                <el-option label="Python" value="Python" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="题型">
              <el-select v-model="form.type" placeholder="选择题型">
                <el-option label="选择题" value="choice" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="难度">
              <el-rate v-model="form.difficulty" :max="3" :colors="['#67c23a', '#e6a23c', '#f56c6c']" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="数量">
              <el-input-number v-model="form.count" :min="1" :max="10" />
            </el-form-item>
          </el-col>
          <el-col :span="16">
            <el-form-item label="知识点">
              <el-input v-model="form.topic" placeholder="可选，输入具体知识点" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleGenerate">
            生成题目
          </el-button>
          <el-button @click="resetForm">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="questions.length > 0" class="result-card">
      <template #header>
        <span>生成结果</span>
      </template>
      <div class="question-list">
        <div
          v-for="(q, idx) in questions"
          :key="idx"
          class="question-item"
        >
          <div class="question-title">
            <el-tag size="small" type="info">{{ idx + 1 }}</el-tag>
            <span class="question-type">{{ difficultyLabel(q.difficulty) }}</span>
            <MarkdownRenderer :content="q.question" />
          </div>
          <div v-if="q.options" class="question-options">
            <div v-for="(opt, oIdx) in q.options" :key="oIdx" class="option">
              {{ String.fromCharCode(65 + oIdx) }}. {{ opt }}
            </div>
          </div>
          <div v-if="q.answer" class="question-answer">
            <strong>答案：</strong>{{ q.answer }}
          </div>
          <div v-if="q.explanation" class="question-explanation">
            <strong>解析：</strong>{{ q.explanation }}
          </div>
        </div>
      </div>
    </el-card>

    <el-card class="history-card">
      <template #header>
        <span>最近题集</span>
      </template>
      <el-empty v-if="!history.length" :image-size="64" description="暂无题集" />
      <div v-else class="history-list">
        <button
          v-for="item in history.slice(0, 6)"
          :key="item.id"
          class="history-row"
          @click="openQuestionDetail(item.id)"
        >
          <div>
            <strong>{{ item.title }}</strong>
            <span>{{ item.question_count }} 题 · {{ formatTime(item.updated_at) }}</span>
          </div>
          <div class="history-actions">
            <el-tag size="small">{{ difficultyLabel(item.difficulty) }}</el-tag>
            <span>查看</span>
          </div>
        </button>
      </div>
    </el-card>

    <el-dialog
      v-model="detailDialogVisible"
      :title="questionDetail?.title || '题集详情'"
      width="760px"
      class="question-detail-dialog"
    >
      <div v-if="detailLoading" class="detail-loading">正在加载题集...</div>
      <template v-else-if="questionDetail">
        <div class="detail-toolbar">
          <div class="detail-meta">
            <el-tag>{{ questionDetail.subject }}</el-tag>
            <el-tag type="info">{{ difficultyLabel(questionDetail.difficulty) }}</el-tag>
            <span>{{ questionDetail.question_count }} 题</span>
            <span>{{ formatTime(questionDetail.updated_at) }}</span>
          </div>
          <div class="detail-actions">
            <el-button size="small" @click="copyQuestionMarkdown">复制全文</el-button>
            <el-button size="small" type="primary" @click="downloadQuestionMarkdown">导出 MD</el-button>
          </div>
        </div>
        <div class="question-list detail-question-list">
          <div
            v-for="(q, idx) in questionDetail.questions"
            :key="idx"
            class="question-item"
          >
            <div class="question-title">
              <el-tag size="small" type="info">{{ idx + 1 }}</el-tag>
              <span class="question-type">{{ difficultyLabel(q.difficulty || questionDetail.difficulty) }}</span>
              <MarkdownRenderer :content="q.question" />
            </div>
            <div v-if="q.options" class="question-options">
              <div v-for="(opt, oIdx) in normalizeOptions(q.options)" :key="oIdx" class="option">
                {{ optionLabel(oIdx, opt) }}
              </div>
            </div>
            <div v-if="q.answer" class="question-answer">
              <strong>答案：</strong>{{ q.answer }}
            </div>
            <div v-if="q.explanation" class="question-explanation">
              <strong>解析：</strong>{{ q.explanation }}
            </div>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { generateQuestions, getQuestionDetail, getQuestionHistory } from '@/api/question'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'

const form = reactive({
  subject: 'Python',
  type: 'choice',
  difficulty: 2,
  count: 5,
  topic: ''
})

const loading = ref(false)
const questions = ref([])
const history = ref([])
const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const questionDetail = ref(null)

const difficultyMap = { 1: 'easy', 2: 'medium', 3: 'hard' }

async function handleGenerate() {
  loading.value = true
  try {
    const payload = {
      subject: form.subject,
      topic: form.topic,
      count: form.count,
      difficulty: difficultyMap[form.difficulty] || 'medium',
      question_type: form.type,
    }
    const res = await generateQuestions(payload)
    if (res.questions && res.questions.length > 0) {
      questions.value = res.questions
      await loadHistory()
      ElMessage.success(`成功生成 ${res.questions.length} 道题目`)
    } else {
      ElMessage.warning('未生成题目，请重试')
    }
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '生成失败')
  } finally {
    loading.value = false
  }
}

function resetForm() {
  form.subject = 'Python'
  form.type = 'choice'
  form.difficulty = 2
  form.count = 5
  form.topic = ''
  questions.value = []
}

function difficultyLabel(value) {
  const labels = { easy: '简单', medium: '中等', hard: '困难' }
  return labels[value] || value || '中等'
}

async function loadHistory() {
  try {
    const res = await getQuestionHistory()
    history.value = res.items || []
  } catch (err) {
    console.warn('load question history failed:', err)
  }
}

async function openQuestionDetail(id) {
  detailDialogVisible.value = true
  detailLoading.value = true
  questionDetail.value = null
  try {
    questionDetail.value = await getQuestionDetail(id)
  } catch (err) {
    detailDialogVisible.value = false
    ElMessage.error(err.response?.data?.detail || err.message || '题集详情加载失败')
  } finally {
    detailLoading.value = false
  }
}

function normalizeOptions(options) {
  if (Array.isArray(options)) return options
  if (options && typeof options === 'object') return Object.values(options)
  return []
}

function optionLabel(index, option) {
  const text = typeof option === 'string' ? option : String(option ?? '')
  const prefix = `${String.fromCharCode(65 + index)}.`
  return text.trim().startsWith(prefix) ? text : `${prefix} ${text}`
}

function buildQuestionMarkdown() {
  if (!questionDetail.value) return ''
  const item = questionDetail.value
  const lines = [
    `# ${item.title || '题集详情'}`,
    '',
    `- 科目：${item.subject || '-'}`,
    `- 难度：${difficultyLabel(item.difficulty)}`,
    `- 题量：${item.question_count || item.questions?.length || 0}`,
    `- 更新时间：${formatTime(item.updated_at) || '-'}`,
    '',
  ]

  ;(item.questions || []).forEach((question, index) => {
    lines.push(`## 第 ${index + 1} 题`, '')
    lines.push(question.question || '（无题干）', '')

    const options = normalizeOptions(question.options)
    if (options.length) {
      lines.push('### 选项')
      options.forEach((option, optionIndex) => {
        lines.push(optionLabel(optionIndex, option))
      })
      lines.push('')
    }

    if (question.answer) {
      lines.push(`**答案：** ${question.answer}`, '')
    }

    if (question.explanation) {
      lines.push(`**解析：** ${question.explanation}`, '')
    }
  })

  return lines.join('\n').trim() + '\n'
}

async function copyQuestionMarkdown() {
  const markdown = buildQuestionMarkdown()
  if (!markdown) return
  try {
    await navigator.clipboard.writeText(markdown)
    ElMessage.success('题集内容已复制')
  } catch (err) {
    ElMessage.error('复制失败，请检查浏览器剪贴板权限')
  }
}

function downloadQuestionMarkdown() {
  const markdown = buildQuestionMarkdown()
  if (!markdown) return
  const filename = `${sanitizeFilename(questionDetail.value?.title || '题集详情')}.md`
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
  return String(value).trim().replace(/[\\/:*?"<>|]/g, '_') || '题集详情'
}

function formatTime(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

onMounted(loadHistory)
</script>

<style scoped>
.question-view {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.config-card {
  border-radius: 12px;
}
.result-card {
  border-radius: 12px;
}
.history-card {
  border-radius: 12px;
}
.question-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.question-item {
  padding: 16px;
  background: #f8fafc;
  border-radius: 8px;
}
.question-title {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-weight: 500;
}
.question-type {
  font-size: 12px;
  color: #64748b;
  white-space: nowrap;
}
.question-options {
  margin-top: 8px;
  padding-left: 32px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.option {
  color: #334155;
}
.question-answer {
  margin-top: 8px;
  padding-left: 32px;
  color: #409eff;
}
.question-explanation {
  margin-top: 6px;
  padding-left: 32px;
  color: #64748b;
}
.history-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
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
  gap: 8px;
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
.detail-question-list {
  max-height: 58vh;
  overflow: auto;
  padding-right: 6px;
}

@media (max-width: 768px) {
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
