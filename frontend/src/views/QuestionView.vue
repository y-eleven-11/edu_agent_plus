<template>
  <div class="question-view">
    <el-card class="panel">
      <template #header>
        <div class="card-header">
          <span>智能出题</span>
          <el-button text type="primary" @click="loadHistory">刷新题库</el-button>
        </div>
      </template>

      <el-form :model="form" label-width="88px">
        <el-row :gutter="16">
          <el-col :span="6">
            <el-form-item label="科目">
              <el-input v-model="form.subject" placeholder="Python" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="题型">
              <el-select v-model="form.type">
                <el-option label="选择题" value="choice" />
                <el-option label="填空题" value="fill_blank" />
                <el-option label="简答题" value="short_answer" />
                <el-option label="综合题" value="mixed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="难度">
              <el-select v-model="form.difficulty">
                <el-option label="简单" value="easy" />
                <el-option label="中等" value="medium" />
                <el-option label="困难" value="hard" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="数量">
              <el-input-number v-model="form.count" :min="1" :max="10" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="知识点">
          <el-input v-model="form.topic" placeholder="可选，例如：列表推导式、异常处理" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleGenerate">生成题目</el-button>
          <el-button @click="resetForm">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="questions.length" class="panel">
      <template #header>
        <div class="card-header">
          <span>生成结果，可编辑后保存到题库</span>
          <div class="header-actions">
            <el-button size="small" @click="copyGenerated">复制</el-button>
            <el-button size="small" @click="downloadGenerated">导出 MD</el-button>
            <el-button size="small" type="primary" :loading="savingGenerated" @click="saveGenerated">保存修改</el-button>
          </div>
        </div>
      </template>

      <div class="editable-list">
        <div v-for="(q, idx) in questions" :key="idx" class="editable-question">
          <div class="question-toolbar">
            <el-tag>{{ idx + 1 }}</el-tag>
            <el-select v-model="q.difficulty" size="small" class="small-select">
              <el-option label="简单" value="easy" />
              <el-option label="中等" value="medium" />
              <el-option label="困难" value="hard" />
            </el-select>
            <el-button text type="danger" @click="removeGeneratedQuestion(idx)">删除</el-button>
          </div>
          <el-input v-model="q.question" type="textarea" :rows="2" placeholder="题干" />
          <div class="option-editor">
            <div v-for="(opt, optIdx) in editableOptions(q)" :key="optIdx" class="option-line">
              <span>{{ String.fromCharCode(65 + optIdx) }}</span>
              <el-input v-model="q.options[optIdx]" placeholder="选项内容" />
              <el-button text type="danger" @click="q.options.splice(optIdx, 1)">删除</el-button>
            </div>
            <el-button size="small" plain @click="addOption(q)">添加选项</el-button>
          </div>
          <el-row :gutter="12">
            <el-col :span="8">
              <el-input v-model="q.answer" placeholder="答案" />
            </el-col>
            <el-col :span="16">
              <el-input v-model="q.explanation" placeholder="解析" />
            </el-col>
          </el-row>
        </div>
      </div>
    </el-card>

    <el-card class="panel">
      <template #header>
        <div class="card-header">
          <span>题库历史</span>
          <span class="muted">{{ history.length }} 条</span>
        </div>
      </template>

      <div class="filters">
        <el-input v-model="filters.keyword" clearable placeholder="搜索标题、科目、知识点" @keyup.enter="loadHistory" />
        <el-select v-model="filters.difficulty" clearable placeholder="难度">
          <el-option label="简单" value="easy" />
          <el-option label="中等" value="medium" />
          <el-option label="困难" value="hard" />
        </el-select>
        <el-checkbox v-model="filters.favorite">只看收藏</el-checkbox>
        <el-button type="primary" @click="loadHistory">查询</el-button>
      </div>

      <el-empty v-if="!history.length" :image-size="64" description="暂无题集" />
      <div v-else class="history-list">
        <div v-for="item in history" :key="item.id" class="history-row">
          <button class="history-main" @click="openQuestionDetail(item.id)">
            <strong>{{ item.title }}</strong>
            <span>{{ item.subject }} · {{ item.topic || '综合练习' }} · {{ item.question_count }} 题 · {{ formatTime(item.updated_at) }}</span>
          </button>
          <div class="row-actions">
            <el-tag size="small">{{ difficultyLabel(item.difficulty) }}</el-tag>
            <el-button text @click="toggleFavorite(item)">{{ item.favorite ? '取消收藏' : '收藏' }}</el-button>
            <el-button text type="primary" @click="regenerateFrom(item)">重生成</el-button>
            <el-button text type="danger" @click="removeHistory(item)">删除</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="detailDialogVisible" :title="questionDetail?.title || '题集详情'" width="860px">
      <div v-if="detailLoading" class="detail-loading">正在加载题集...</div>
      <template v-else-if="questionDetail">
        <el-form label-width="76px">
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="标题">
                <el-input v-model="questionDetail.title" />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item label="科目">
                <el-input v-model="questionDetail.subject" />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item label="难度">
                <el-select v-model="questionDetail.difficulty">
                  <el-option label="简单" value="easy" />
                  <el-option label="中等" value="medium" />
                  <el-option label="困难" value="hard" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="知识点">
            <el-input v-model="questionDetail.topic" />
          </el-form-item>
        </el-form>

        <div class="dialog-actions">
          <el-checkbox v-model="questionDetail.favorite">收藏</el-checkbox>
          <span class="fill"></span>
          <el-button @click="copyDetail">复制</el-button>
          <el-button @click="downloadDetail">导出 MD</el-button>
          <el-button type="primary" :loading="detailSaving" @click="saveDetail">保存</el-button>
        </div>

        <div class="editable-list dialog-list">
          <div v-for="(q, idx) in questionDetail.questions" :key="idx" class="editable-question">
            <div class="question-toolbar">
              <el-tag>{{ idx + 1 }}</el-tag>
              <el-button text type="danger" @click="questionDetail.questions.splice(idx, 1)">删除</el-button>
            </div>
            <el-input v-model="q.question" type="textarea" :rows="2" />
            <div class="option-editor">
              <div v-for="(opt, optIdx) in editableOptions(q)" :key="optIdx" class="option-line">
                <span>{{ String.fromCharCode(65 + optIdx) }}</span>
                <el-input v-model="q.options[optIdx]" />
                <el-button text type="danger" @click="q.options.splice(optIdx, 1)">删除</el-button>
              </div>
              <el-button size="small" plain @click="addOption(q)">添加选项</el-button>
            </div>
            <el-input v-model="q.answer" placeholder="答案" />
            <el-input v-model="q.explanation" placeholder="解析" />
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  deleteQuestionSet,
  generateQuestions,
  getQuestionDetail,
  getQuestionHistory,
  updateQuestionSet,
} from '@/api/question'

const form = reactive({
  subject: 'Python',
  type: 'choice',
  difficulty: 'medium',
  count: 5,
  topic: '',
})
const filters = reactive({ keyword: '', difficulty: '', favorite: false })
const loading = ref(false)
const savingGenerated = ref(false)
const questions = ref([])
const currentQuestionSetId = ref('')
const history = ref([])
const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const detailSaving = ref(false)
const questionDetail = ref(null)

async function handleGenerate() {
  loading.value = true
  try {
    const res = await generateQuestions({
      subject: form.subject,
      topic: form.topic,
      count: form.count,
      difficulty: form.difficulty,
      question_type: form.type,
    })
    questions.value = normalizeQuestions(res.questions || [])
    currentQuestionSetId.value = res.question_set_id || ''
    await loadHistory()
    ElMessage.success(`成功生成 ${questions.value.length} 道题目`)
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '生成失败')
  } finally {
    loading.value = false
  }
}

function normalizeQuestions(items) {
  return items.map((item) => ({
    question: item.question || '',
    options: Array.isArray(item.options) ? [...item.options] : [],
    answer: item.answer || '',
    explanation: item.explanation || '',
    difficulty: item.difficulty || form.difficulty,
  }))
}

function editableOptions(question) {
  if (!Array.isArray(question.options)) question.options = []
  return question.options
}

function addOption(question) {
  editableOptions(question).push('')
}

function removeGeneratedQuestion(index) {
  questions.value.splice(index, 1)
}

async function saveGenerated() {
  if (!currentQuestionSetId.value) {
    ElMessage.warning('当前题集还没有保存记录，请重新生成后再保存')
    return
  }
  savingGenerated.value = true
  try {
    await updateQuestionSet(currentQuestionSetId.value, {
      title: `${form.subject} - ${form.topic || '综合练习'}`,
      subject: form.subject,
      topic: form.topic,
      difficulty: form.difficulty,
      question_type: form.type,
      questions: questions.value,
    })
    await loadHistory()
    ElMessage.success('题集已保存')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    savingGenerated.value = false
  }
}

async function loadHistory() {
  const params = {
    keyword: filters.keyword || undefined,
    difficulty: filters.difficulty || undefined,
    favorite: filters.favorite ? 1 : undefined,
  }
  const res = await getQuestionHistory(params)
  history.value = res.items || []
}

async function openQuestionDetail(id) {
  detailDialogVisible.value = true
  detailLoading.value = true
  questionDetail.value = null
  try {
    const detail = await getQuestionDetail(id)
    detail.questions = normalizeQuestions(detail.questions || [])
    detail.favorite = !!detail.favorite
    questionDetail.value = detail
  } catch (err) {
    detailDialogVisible.value = false
    ElMessage.error(err.response?.data?.detail || err.message || '题集详情加载失败')
  } finally {
    detailLoading.value = false
  }
}

async function saveDetail() {
  if (!questionDetail.value) return
  detailSaving.value = true
  try {
    questionDetail.value = await updateQuestionSet(questionDetail.value.id, {
      title: questionDetail.value.title,
      subject: questionDetail.value.subject,
      topic: questionDetail.value.topic,
      difficulty: questionDetail.value.difficulty,
      question_type: questionDetail.value.question_type,
      favorite: !!questionDetail.value.favorite,
      questions: questionDetail.value.questions,
    })
    questionDetail.value.questions = normalizeQuestions(questionDetail.value.questions || [])
    questionDetail.value.favorite = !!questionDetail.value.favorite
    await loadHistory()
    ElMessage.success('题集已保存')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    detailSaving.value = false
  }
}

async function toggleFavorite(item) {
  try {
    await updateQuestionSet(item.id, { favorite: !item.favorite })
    item.favorite = item.favorite ? 0 : 1
    ElMessage.success(item.favorite ? '已收藏' : '已取消收藏')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '操作失败')
  }
}

function regenerateFrom(item) {
  form.subject = item.subject
  form.topic = item.topic || ''
  form.difficulty = item.difficulty || 'medium'
  form.type = item.question_type || 'choice'
  form.count = item.question_count || 5
  handleGenerate()
}

async function removeHistory(item) {
  await ElMessageBox.confirm(`确定删除「${item.title}」吗？`, '删除题集', { type: 'warning' })
  await deleteQuestionSet(item.id)
  await loadHistory()
  if (questionDetail.value?.id === item.id) detailDialogVisible.value = false
  ElMessage.success('已删除')
}

function resetForm() {
  form.subject = 'Python'
  form.type = 'choice'
  form.difficulty = 'medium'
  form.count = 5
  form.topic = ''
  questions.value = []
  currentQuestionSetId.value = ''
}

function buildMarkdown(item, items) {
  const lines = [`# ${item.title || '题集'}`, '', `- 科目：${item.subject || '-'}`, `- 知识点：${item.topic || '-'}`, `- 难度：${difficultyLabel(item.difficulty)}`, '']
  items.forEach((q, idx) => {
    lines.push(`## 第 ${idx + 1} 题`, '', q.question || '', '')
    ;(q.options || []).forEach((opt, optIdx) => lines.push(`${String.fromCharCode(65 + optIdx)}. ${opt}`))
    if (q.options?.length) lines.push('')
    lines.push(`答案：${q.answer || '-'}`, '')
    if (q.explanation) lines.push(`解析：${q.explanation}`, '')
  })
  return lines.join('\n').trim() + '\n'
}

function generatedItemMeta() {
  return { title: `${form.subject} - ${form.topic || '综合练习'}`, subject: form.subject, topic: form.topic, difficulty: form.difficulty }
}

async function copyGenerated() {
  await copyText(buildMarkdown(generatedItemMeta(), questions.value), '生成结果已复制')
}

function downloadGenerated() {
  downloadText(buildMarkdown(generatedItemMeta(), questions.value), `${generatedItemMeta().title}.md`)
}

async function copyDetail() {
  await copyText(buildMarkdown(questionDetail.value, questionDetail.value.questions || []), '题集已复制')
}

function downloadDetail() {
  downloadText(buildMarkdown(questionDetail.value, questionDetail.value.questions || []), `${questionDetail.value.title || '题集'}.md`)
}

async function copyText(text, message) {
  await navigator.clipboard.writeText(text)
  ElMessage.success(message)
}

function downloadText(text, filename) {
  const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = sanitizeFilename(filename)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

function difficultyLabel(value) {
  return { easy: '简单', medium: '中等', hard: '困难' }[value] || value || '中等'
}

function sanitizeFilename(value) {
  return String(value).trim().replace(/[\\/:*?"<>|]/g, '_') || '题集.md'
}

function formatTime(value) {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : ''
}

onMounted(loadHistory)
</script>

<style scoped>
.question-view {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding-bottom: 20px;
}
.panel {
  border-radius: 12px;
}
.card-header,
.header-actions,
.filters,
.question-toolbar,
.option-line,
.history-row,
.row-actions,
.dialog-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}
.card-header,
.history-row,
.dialog-actions {
  justify-content: space-between;
}
.muted {
  color: var(--text-muted);
  font-size: 13px;
}
.filters {
  margin-bottom: 14px;
}
.filters .el-input {
  max-width: 320px;
}
.editable-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.editable-question {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: #f8fafc;
}
.question-toolbar {
  justify-content: flex-start;
}
.small-select {
  width: 104px;
}
.option-editor {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.option-line span {
  width: 22px;
  color: var(--text-muted);
}
.history-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.history-row {
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}
.history-main {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
}
.history-main strong,
.history-main span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.history-main span {
  color: var(--text-muted);
  font-size: 12px;
}
.row-actions {
  flex-shrink: 0;
}
.detail-loading {
  padding: 32px 0;
  text-align: center;
  color: var(--text-muted);
}
.dialog-list {
  max-height: 58vh;
  overflow: auto;
  padding-right: 4px;
}
.fill {
  flex: 1;
}
@media (max-width: 900px) {
  .filters,
  .history-row,
  .row-actions {
    align-items: stretch;
    flex-direction: column;
  }
  .filters .el-input {
    max-width: none;
  }
}
</style>
