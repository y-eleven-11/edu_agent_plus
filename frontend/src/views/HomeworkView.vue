<template>
  <div class="homework-view">
    <el-row :gutter="18">
      <el-col :span="10">
        <el-card class="panel">
          <template #header>
            <span>作业批改</span>
          </template>
          <el-form :model="form" label-position="top" class="grade-form">
            <el-form-item label="科目">
              <el-input v-model="form.subject" placeholder="Python" />
            </el-form-item>
            <el-form-item label="题目">
              <el-input v-model="form.question" type="textarea" :rows="5" placeholder="请输入题目内容" />
            </el-form-item>
            <el-form-item label="学生答案">
              <el-input v-model="form.student_answer" type="textarea" :rows="7" placeholder="请输入学生答案" />
            </el-form-item>
            <el-form-item label="标准答案">
              <el-input v-model="form.standard_answer" type="textarea" :rows="4" placeholder="可选，用于提升批改一致性" />
            </el-form-item>
          </el-form>
          <el-button type="primary" class="wide-btn" :loading="loading" @click="handleGrade">开始批改</el-button>
        </el-card>
      </el-col>

      <el-col :span="14">
        <el-card v-if="result" class="panel">
          <template #header>
            <div class="card-header">
              <span>批改结果，可编辑后保存</span>
              <el-tag :type="confidenceTagType">置信度 {{ ((result.confidence || 0) * 100).toFixed(1) }}%</el-tag>
            </div>
          </template>

          <el-form label-width="88px">
            <el-form-item label="标题">
              <el-input v-model="result.title" />
            </el-form-item>
            <el-row :gutter="12">
              <el-col :span="8">
                <el-form-item label="总分">
                  <el-input-number v-model="result.total_score" :min="0" :max="100" />
                </el-form-item>
              </el-col>
              <el-col :span="16">
                <el-form-item label="状态">
                  <el-select v-model="result.status">
                    <el-option label="已批改" value="graded" />
                    <el-option label="待审核" value="review_required" />
                    <el-option label="已审核" value="reviewed" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="反馈">
              <el-input v-model="result.overall_feedback" type="textarea" :rows="4" />
            </el-form-item>
          </el-form>

          <div class="section-title">评分维度</div>
          <div class="rubric-editor">
            <div v-for="(item, idx) in result.rubric_items" :key="idx" class="rubric-row">
              <el-input v-model="item.dimension" placeholder="维度" />
              <el-input-number v-model="item.score" :min="0" :max="100" />
              <el-input v-model="item.feedback" placeholder="评语" />
              <el-button text type="danger" @click="result.rubric_items.splice(idx, 1)">删除</el-button>
            </div>
            <el-button size="small" plain @click="addRubric(result)">添加评分维度</el-button>
          </div>

          <div class="section-title">改进建议</div>
          <div class="suggestion-editor">
            <div v-for="(item, idx) in result.suggestions" :key="idx" class="suggestion-row">
              <el-input v-model="result.suggestions[idx]" />
              <el-button text type="danger" @click="result.suggestions.splice(idx, 1)">删除</el-button>
            </div>
            <el-button size="small" plain @click="result.suggestions.push('')">添加建议</el-button>
          </div>

          <div class="result-actions">
            <el-checkbox v-model="result.favorite">收藏</el-checkbox>
            <span class="fill"></span>
            <el-button @click="copyResult">复制</el-button>
            <el-button @click="downloadResult">导出 MD</el-button>
            <el-button type="primary" :loading="savingResult" @click="saveResult">保存修改</el-button>
          </div>

          <el-alert
            v-if="result.confidence !== undefined && result.confidence < 0.7"
            title="AI 对该批改结果的置信度较低，建议进入人工审核。"
            type="warning"
            show-icon
            :closable="false"
            class="review-alert"
          />
        </el-card>
        <el-empty v-else description="提交作业后将显示批改结果" />
      </el-col>
    </el-row>

    <el-card class="panel history-card">
      <template #header>
        <div class="card-header">
          <span>批改历史</span>
          <el-button text type="primary" @click="$router.push('/review')">审核中心</el-button>
        </div>
      </template>

      <div class="filters">
        <el-input v-model="filters.keyword" clearable placeholder="搜索题目、答案、反馈" @keyup.enter="loadHistory" />
        <el-select v-model="filters.status" clearable placeholder="状态">
          <el-option label="已批改" value="graded" />
          <el-option label="待审核" value="review_required" />
          <el-option label="已审核" value="reviewed" />
        </el-select>
        <el-checkbox v-model="filters.favorite">只看收藏</el-checkbox>
        <el-button type="primary" @click="loadHistory">查询</el-button>
      </div>

      <el-empty v-if="!history.length" :image-size="64" description="暂无批改记录" />
      <div v-else class="history-list">
        <div v-for="item in history" :key="item.id" class="history-row">
          <button class="history-main" @click="openGradeDetail(item.id)">
            <strong>{{ item.title || item.question || '作业批改记录' }}</strong>
            <span>{{ item.subject }} · {{ formatStatus(item.status) }} · {{ item.total_score ?? '-' }} 分 · {{ formatTime(item.updated_at) }}</span>
          </button>
          <div class="row-actions">
            <el-tag :type="item.status === 'review_required' ? 'warning' : 'success'" size="small">{{ formatStatus(item.status) }}</el-tag>
            <el-button text @click="toggleFavorite(item)">{{ item.favorite ? '取消收藏' : '收藏' }}</el-button>
            <el-button text type="primary" @click="regradeFrom(item)">重批改</el-button>
            <el-button text type="danger" @click="removeHistory(item)">删除</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="detailDialogVisible" :title="gradeDetail?.title || '批改详情'" width="860px">
      <div v-if="gradeDetail" class="detail-content">
        <el-form label-width="88px">
          <el-form-item label="标题">
            <el-input v-model="gradeDetail.title" />
          </el-form-item>
          <el-row :gutter="12">
            <el-col :span="8">
              <el-form-item label="科目">
                <el-input v-model="gradeDetail.subject" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="总分">
                <el-input-number v-model="gradeDetail.total_score" :min="0" :max="100" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="状态">
                <el-select v-model="gradeDetail.status">
                  <el-option label="已批改" value="graded" />
                  <el-option label="待审核" value="review_required" />
                  <el-option label="已审核" value="reviewed" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="题目">
            <el-input v-model="gradeDetail.question" type="textarea" :rows="3" />
          </el-form-item>
          <el-form-item label="学生答案">
            <el-input v-model="gradeDetail.content" type="textarea" :rows="4" />
          </el-form-item>
          <el-form-item label="反馈">
            <el-input v-model="gradeDetail.feedback" type="textarea" :rows="4" />
          </el-form-item>
        </el-form>

        <div class="section-title">评分维度</div>
        <div class="rubric-editor">
          <div v-for="(item, idx) in gradeDetail.rubric_items" :key="idx" class="rubric-row">
            <el-input v-model="item.dimension" placeholder="维度" />
            <el-input-number v-model="item.score" :min="0" :max="100" />
            <el-input v-model="item.feedback" placeholder="评语" />
            <el-button text type="danger" @click="gradeDetail.rubric_items.splice(idx, 1)">删除</el-button>
          </div>
          <el-button size="small" plain @click="addRubric(gradeDetail)">添加评分维度</el-button>
        </div>

        <div class="result-actions">
          <el-checkbox v-model="gradeDetail.favorite">收藏</el-checkbox>
          <span class="fill"></span>
          <el-button @click="copyDetail">复制</el-button>
          <el-button @click="downloadDetail">导出 MD</el-button>
          <el-button type="primary" :loading="detailSaving" @click="saveDetail">保存</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  deleteGradeDetail,
  getGradeDetail,
  getGradeHistory,
  gradeHomework,
  updateGradeDetail,
} from '@/api/homework'

const form = reactive({
  subject: 'Python',
  question: '',
  student_answer: '',
  standard_answer: '',
})
const filters = reactive({ keyword: '', status: '', favorite: false })
const loading = ref(false)
const savingResult = ref(false)
const detailSaving = ref(false)
const result = ref(null)
const history = ref([])
const detailDialogVisible = ref(false)
const gradeDetail = ref(null)

const confidenceTagType = computed(() => {
  const c = result.value?.confidence ?? 1
  if (c >= 0.9) return 'success'
  if (c >= 0.7) return 'warning'
  return 'danger'
})

async function handleGrade() {
  if (!form.question.trim() || !form.student_answer.trim()) {
    ElMessage.warning('请填写题目和学生答案')
    return
  }
  loading.value = true
  try {
    const res = await gradeHomework({ ...form })
    result.value = {
      ...res,
      title: form.question.slice(0, 48) || '作业批改记录',
      subject: form.subject,
      question: form.question,
      content: form.student_answer,
      standard_answer: form.standard_answer,
      status: res.review_task_id ? 'review_required' : 'graded',
      favorite: false,
      overall_feedback: res.overall_feedback || '',
      rubric_items: res.rubric_items || [],
      suggestions: res.suggestions || [],
    }
    await loadHistory()
    ElMessage.success('批改完成')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '批改失败')
  } finally {
    loading.value = false
  }
}

async function saveResult() {
  if (!result.value?.submission_id) {
    ElMessage.warning('缺少批改记录 ID')
    return
  }
  savingResult.value = true
  try {
    await updateGradeDetail(result.value.submission_id, payloadFrom(result.value))
    await loadHistory()
    ElMessage.success('批改结果已保存')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    savingResult.value = false
  }
}

async function loadHistory() {
  const res = await getGradeHistory({
    keyword: filters.keyword || undefined,
    status: filters.status || undefined,
    favorite: filters.favorite ? 1 : undefined,
  })
  history.value = res.items || []
}

async function openGradeDetail(id) {
  try {
    const detail = await getGradeDetail(id)
    detail.favorite = !!detail.favorite
    detail.rubric_items = detail.rubric_items || []
    detail.suggestions = detail.suggestions || []
    gradeDetail.value = detail
    detailDialogVisible.value = true
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '批改详情加载失败')
  }
}

async function saveDetail() {
  if (!gradeDetail.value) return
  detailSaving.value = true
  try {
    gradeDetail.value = await updateGradeDetail(gradeDetail.value.id, payloadFrom(gradeDetail.value))
    gradeDetail.value.favorite = !!gradeDetail.value.favorite
    await loadHistory()
    ElMessage.success('批改记录已保存')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    detailSaving.value = false
  }
}

function payloadFrom(item) {
  return {
    title: item.title,
    subject: item.subject,
    question: item.question,
    content: item.content,
    standard_answer: item.standard_answer,
    status: item.status,
    total_score: item.total_score,
    confidence: item.confidence,
    feedback: item.overall_feedback ?? item.feedback,
    rubric_items: item.rubric_items || [],
    suggestions: item.suggestions || [],
    favorite: !!item.favorite,
  }
}

async function toggleFavorite(item) {
  await updateGradeDetail(item.id, { favorite: !item.favorite })
  item.favorite = item.favorite ? 0 : 1
  ElMessage.success(item.favorite ? '已收藏' : '已取消收藏')
}

async function regradeFrom(item) {
  const detail = await getGradeDetail(item.id)
  form.subject = detail.subject || 'Python'
  form.question = detail.question || ''
  form.student_answer = detail.content || ''
  form.standard_answer = detail.standard_answer || ''
  handleGrade()
}

async function removeHistory(item) {
  await ElMessageBox.confirm(`确定删除「${item.title || '批改记录'}」吗？`, '删除记录', { type: 'warning' })
  await deleteGradeDetail(item.id)
  await loadHistory()
  if (gradeDetail.value?.id === item.id) detailDialogVisible.value = false
  ElMessage.success('已删除')
}

function addRubric(target) {
  if (!Array.isArray(target.rubric_items)) target.rubric_items = []
  target.rubric_items.push({ dimension: '', score: 0, feedback: '' })
}

function buildMarkdown(item) {
  const feedback = item.overall_feedback ?? item.feedback ?? ''
  const lines = [
    `# ${item.title || '作业批改报告'}`,
    '',
    `- 科目：${item.subject || '-'}`,
    `- 总分：${item.total_score ?? '-'} / 100`,
    `- 状态：${formatStatus(item.status)}`,
    '',
    '## 题目',
    '',
    item.question || '',
    '',
    '## 学生答案',
    '',
    item.content || '',
    '',
    '## 反馈',
    '',
    feedback,
    '',
    '## 评分维度',
    '',
  ]
  ;(item.rubric_items || []).forEach((r) => lines.push(`- ${r.dimension || '维度'}：${r.score ?? '-'} 分，${r.feedback || ''}`))
  if (item.suggestions?.length) {
    lines.push('', '## 改进建议', '')
    item.suggestions.forEach((s) => lines.push(`- ${s}`))
  }
  return lines.join('\n').trim() + '\n'
}

async function copyResult() {
  await navigator.clipboard.writeText(buildMarkdown(result.value))
  ElMessage.success('批改报告已复制')
}

function downloadResult() {
  downloadText(buildMarkdown(result.value), `${result.value.title || '作业批改报告'}.md`)
}

async function copyDetail() {
  await navigator.clipboard.writeText(buildMarkdown(gradeDetail.value))
  ElMessage.success('批改报告已复制')
}

function downloadDetail() {
  downloadText(buildMarkdown(gradeDetail.value), `${gradeDetail.value.title || '作业批改报告'}.md`)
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

function formatStatus(value) {
  return { graded: '已批改', review_required: '待审核', reviewed: '已审核', pending: '待处理' }[value] || value || '已批改'
}

function sanitizeFilename(value) {
  return String(value).trim().replace(/[\\/:*?"<>|]/g, '_') || '作业批改报告.md'
}

function formatTime(value) {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : ''
}

onMounted(loadHistory)
</script>

<style scoped>
.homework-view {
  padding-bottom: 20px;
}
.panel {
  border-radius: 12px;
}
.grade-form :deep(.el-input-number),
.grade-form :deep(.el-select),
.wide-btn {
  width: 100%;
}
.card-header,
.filters,
.rubric-row,
.suggestion-row,
.result-actions,
.history-row,
.row-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}
.card-header,
.result-actions,
.history-row {
  justify-content: space-between;
}
.section-title {
  margin: 12px 0 8px;
  color: var(--text-secondary);
  font-weight: 600;
}
.rubric-editor,
.suggestion-editor,
.history-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.rubric-row .el-input:first-child {
  width: 150px;
  flex: none;
}
.rubric-row .el-input:last-of-type,
.suggestion-row .el-input {
  flex: 1;
}
.result-actions {
  margin-top: 16px;
}
.review-alert {
  margin-top: 14px;
}
.history-card {
  margin-top: 18px;
}
.filters {
  margin-bottom: 14px;
}
.filters .el-input {
  max-width: 320px;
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
.detail-content {
  max-height: 68vh;
  overflow: auto;
  padding-right: 4px;
}
.fill {
  flex: 1;
}
@media (max-width: 900px) {
  .filters,
  .history-row,
  .row-actions,
  .rubric-row {
    align-items: stretch;
    flex-direction: column;
  }
  .filters .el-input,
  .rubric-row .el-input:first-child {
    width: 100%;
    max-width: none;
  }
}
</style>
