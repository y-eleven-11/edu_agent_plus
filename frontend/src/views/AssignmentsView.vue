<template>
  <div class="assignments-view">
    <el-row :gutter="18">
      <el-col :span="8">
        <el-card class="panel">
          <template #header>
            <div class="card-header">
              <span>创建作业</span>
              <el-button text type="primary" @click="resetAssignmentForm">新建</el-button>
            </div>
          </template>
          <el-form :model="assignmentForm" label-position="top">
            <el-form-item label="标题">
              <el-input v-model="assignmentForm.title" placeholder="例如：列表推导式练习" />
            </el-form-item>
            <el-form-item label="科目">
              <el-input v-model="assignmentForm.subject" placeholder="Python" />
            </el-form-item>
            <el-form-item label="关联知识点">
              <el-select v-model="assignmentForm.knowledge_point_id" clearable filterable placeholder="可选">
                <el-option v-for="item in points" :key="item.id" :label="item.title" :value="item.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="作业题目">
              <el-input v-model="assignmentForm.question" type="textarea" :rows="5" />
            </el-form-item>
            <el-form-item label="标准答案">
              <el-input v-model="assignmentForm.standard_answer" type="textarea" :rows="4" />
            </el-form-item>
            <el-form-item label="状态">
              <el-select v-model="assignmentForm.status">
                <el-option label="草稿" value="draft" />
                <el-option label="已发布" value="published" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-form>
          <el-button type="primary" class="wide-btn" @click="saveAssignment">
            {{ assignmentForm.id ? '保存作业' : '创建作业' }}
          </el-button>
        </el-card>

        <el-card class="panel list-panel">
          <template #header>
            <div class="card-header">
              <span>作业列表</span>
              <el-button text type="primary" @click="loadAssignments">刷新</el-button>
            </div>
          </template>
          <el-input v-model="filters.keyword" clearable placeholder="搜索作业" class="filter-input" @keyup.enter="loadAssignments" />
          <el-empty v-if="!assignments.length" description="暂无作业" />
          <div v-else class="compact-list">
            <div v-for="item in assignments" :key="item.id" class="compact-row" :class="{ active: selectedAssignmentId === item.id }">
              <button @click="selectAssignment(item)">
                <strong>{{ item.title }}</strong>
                <span>{{ statusLabel(item.status) }} · {{ item.submission_count }} 份 · 平均 {{ item.average_score ?? '-' }}</span>
              </button>
              <el-button text type="danger" @click="removeAssignment(item)">删除</el-button>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="9">
        <el-card class="panel">
          <template #header>
            <div class="card-header">
              <span>学生答案导入与批改</span>
              <el-button type="primary" plain :disabled="!selectedAssignmentId" :loading="grading" @click="batchGrade">
                批量 AI 批改
              </el-button>
            </div>
          </template>
          <el-alert
            title="批量导入格式：student_name,student_identifier,answer。也支持中文表头：姓名,学号,答案。"
            type="info"
            :closable="false"
            class="hint"
          />
          <el-input v-model="importText" type="textarea" :rows="7" placeholder="student_name,student_identifier,answer&#10;张三,2026001,这里填写学生答案" />
          <div class="import-actions">
            <el-button :disabled="!selectedAssignmentId" @click="importAnswers">批量导入学生答案</el-button>
            <el-button :disabled="!selectedAssignmentId" @click="loadSubmissions">刷新提交</el-button>
          </div>

          <el-table :data="submissions" border class="submission-table" height="430">
            <el-table-column prop="student_name" label="学生" width="110" />
            <el-table-column prop="status" label="状态" width="96">
              <template #default="{ row }">
                <el-tag :type="row.status === 'review_required' ? 'warning' : row.status === 'pending' ? 'info' : 'success'" size="small">
                  {{ submissionStatus(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="total_score" label="分数" width="76" />
            <el-table-column prop="feedback" label="反馈" min-width="180" show-overflow-tooltip />
            <el-table-column label="操作" width="96">
              <template #default="{ row }">
                <el-button text type="primary" @click="openReview(row)">复核</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="7">
        <el-card class="panel">
          <template #header>
            <div class="card-header">
              <span>成绩统计</span>
              <el-button text type="primary" :disabled="!selectedAssignmentId" @click="loadAnalysis">刷新</el-button>
            </div>
          </template>
          <el-empty v-if="!statistics" description="选择作业后查看统计" />
          <div v-else class="stats">
            <div class="stat-grid">
              <div><strong>{{ statistics.total }}</strong><span>提交数</span></div>
              <div><strong>{{ statistics.graded }}</strong><span>已批改</span></div>
              <div><strong>{{ statistics.average_score ?? '-' }}</strong><span>平均分</span></div>
              <div><strong>{{ percent(statistics.pass_rate) }}</strong><span>及格率</span></div>
            </div>
            <div class="bucket-list">
              <div v-for="(count, label) in statistics.score_buckets" :key="label">
                <span>{{ label }}</span>
                <el-progress :percentage="bucketPercent(count)" :stroke-width="8" />
              </div>
            </div>
          </div>
        </el-card>

        <el-card class="panel analysis-panel">
          <template #header><span>学情分析与补救练习</span></template>
          <el-empty v-if="!analysis" description="暂无学情分析" />
          <template v-else>
            <p class="analysis-summary">{{ analysis.summary }}</p>
            <div class="weak-list">
              <el-tag v-for="item in analysis.statistics.weak_points" :key="item.text" type="warning">
                {{ item.text }} × {{ item.count }}
              </el-tag>
            </div>
            <div class="recommend-list">
              <div v-for="item in analysis.recommendations" :key="item.title" class="recommend-card">
                <strong>{{ item.title }}</strong>
                <span>{{ item.target }}</span>
                <p>{{ item.prompt }}</p>
              </div>
            </div>
          </template>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="reviewDialogVisible" title="人工复核" width="720px">
      <template v-if="reviewForm.id">
        <el-form label-width="88px">
          <el-form-item label="学生">
            <el-input v-model="reviewForm.student_name" disabled />
          </el-form-item>
          <el-form-item label="答案">
            <el-input v-model="reviewForm.answer" type="textarea" :rows="4" disabled />
          </el-form-item>
          <el-form-item label="分数">
            <el-input-number v-model="reviewForm.total_score" :min="0" :max="100" />
          </el-form-item>
          <el-form-item label="反馈">
            <el-input v-model="reviewForm.feedback" type="textarea" :rows="4" />
          </el-form-item>
          <el-form-item label="复核意见">
            <el-input v-model="reviewForm.review_feedback" type="textarea" :rows="3" />
          </el-form-item>
        </el-form>
      </template>
      <template #footer>
        <el-button @click="reviewDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveReview">保存复核</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  batchGradeAssignment,
  createAssignment,
  deleteAssignment,
  getAssignmentAnalysis,
  getAssignmentStatistics,
  getAssignmentSubmissions,
  getAssignments,
  importAssignmentSubmissions,
  reviewAssignmentSubmission,
  updateAssignment,
} from '@/api/assignments'
import { getKnowledgePoints } from '@/api/resources'

const assignments = ref([])
const submissions = ref([])
const points = ref([])
const selectedAssignmentId = ref('')
const statistics = ref(null)
const analysis = ref(null)
const grading = ref(false)
const importText = ref('')
const reviewDialogVisible = ref(false)
const filters = reactive({ keyword: '' })
const assignmentForm = reactive({
  id: '',
  title: '',
  subject: 'Python',
  question: '',
  standard_answer: '',
  knowledge_point_id: '',
  due_at: '',
  status: 'draft',
})
const reviewForm = reactive({
  id: '',
  student_name: '',
  answer: '',
  total_score: 0,
  feedback: '',
  review_feedback: '',
})

async function loadAssignments() {
  const res = await getAssignments({ keyword: filters.keyword || undefined })
  assignments.value = res.items || []
}

async function loadPoints() {
  const res = await getKnowledgePoints()
  points.value = res.items || []
}

async function saveAssignment() {
  if (!assignmentForm.title.trim() || !assignmentForm.question.trim()) {
    ElMessage.warning('请填写标题和作业题目')
    return
  }
  const payload = { ...assignmentForm, knowledge_point_id: assignmentForm.knowledge_point_id || null }
  if (assignmentForm.id) {
    await updateAssignment(assignmentForm.id, payload)
  } else {
    await createAssignment(payload)
  }
  resetAssignmentForm()
  await loadAssignments()
  ElMessage.success('作业已保存')
}

function selectAssignment(item) {
  Object.assign(assignmentForm, item)
  selectedAssignmentId.value = item.id
  loadSubmissions()
  loadAnalysis()
}

function resetAssignmentForm() {
  Object.assign(assignmentForm, { id: '', title: '', subject: 'Python', question: '', standard_answer: '', knowledge_point_id: '', due_at: '', status: 'draft' })
}

async function removeAssignment(item) {
  await ElMessageBox.confirm(`确定删除作业「${item.title}」及其学生提交吗？`, '删除作业', { type: 'warning' })
  await deleteAssignment(item.id)
  if (selectedAssignmentId.value === item.id) {
    selectedAssignmentId.value = ''
    submissions.value = []
    statistics.value = null
    analysis.value = null
  }
  await loadAssignments()
  ElMessage.success('作业已删除')
}

async function importAnswers() {
  if (!selectedAssignmentId.value) return
  const res = await importAssignmentSubmissions(selectedAssignmentId.value, { csv_text: importText.value })
  importText.value = ''
  await loadSubmissions()
  await loadAssignments()
  ElMessage.success(`已导入 ${res.count} 份答案`)
}

async function loadSubmissions() {
  if (!selectedAssignmentId.value) return
  const res = await getAssignmentSubmissions(selectedAssignmentId.value)
  submissions.value = res.items || []
}

async function batchGrade() {
  if (!selectedAssignmentId.value) return
  grading.value = true
  try {
    const res = await batchGradeAssignment(selectedAssignmentId.value)
    await loadSubmissions()
    await loadAssignments()
    await loadAnalysis()
    ElMessage.success(`已批改 ${res.count} 份答案`)
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '批量批改失败')
  } finally {
    grading.value = false
  }
}

function openReview(row) {
  Object.assign(reviewForm, {
    id: row.id,
    student_name: row.student_name,
    answer: row.answer,
    total_score: row.total_score ?? 0,
    feedback: row.feedback || '',
    review_feedback: row.review_feedback || '',
  })
  reviewDialogVisible.value = true
}

async function saveReview() {
  await reviewAssignmentSubmission(reviewForm.id, {
    total_score: reviewForm.total_score,
    feedback: reviewForm.feedback,
    review_feedback: reviewForm.review_feedback,
    status: 'reviewed',
  })
  reviewDialogVisible.value = false
  await loadSubmissions()
  await loadAnalysis()
  ElMessage.success('复核已保存')
}

async function loadAnalysis() {
  if (!selectedAssignmentId.value) return
  const [stats, ana] = await Promise.all([
    getAssignmentStatistics(selectedAssignmentId.value),
    getAssignmentAnalysis(selectedAssignmentId.value),
  ])
  statistics.value = stats
  analysis.value = ana
}

function statusLabel(value) {
  return { draft: '草稿', published: '已发布', grading: '批改中', completed: '已完成' }[value] || value
}

function submissionStatus(value) {
  return { pending: '待批改', graded: '已批改', review_required: '待复核', reviewed: '已复核' }[value] || value
}

function percent(value) {
  return value === null || value === undefined ? '-' : `${Math.round(value * 100)}%`
}

function bucketPercent(count) {
  if (!statistics.value?.graded) return 0
  return Math.round((count / statistics.value.graded) * 100)
}

onMounted(() => {
  loadAssignments()
  loadPoints()
})
</script>

<style scoped>
.assignments-view {
  padding-bottom: 20px;
}
.panel {
  border-radius: 12px;
}
.list-panel,
.analysis-panel {
  margin-top: 16px;
}
.card-header,
.compact-row,
.import-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.wide-btn {
  width: 100%;
}
.filter-input,
.hint {
  margin-bottom: 12px;
}
.compact-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.compact-row {
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}
.compact-row.active {
  border-color: var(--primary);
  background: #eef2ff;
}
.compact-row button {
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
.compact-row strong,
.compact-row span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.compact-row span {
  color: var(--text-muted);
  font-size: 12px;
}
.import-actions {
  justify-content: flex-start;
  margin: 12px 0;
}
.submission-table {
  margin-top: 8px;
}
.stats {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.stat-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.stat-grid div {
  padding: 14px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: #f8fafc;
}
.stat-grid strong {
  display: block;
  font-size: 24px;
  color: var(--primary);
}
.stat-grid span,
.analysis-summary,
.recommend-card span {
  color: var(--text-secondary);
  font-size: 13px;
}
.bucket-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bucket-list > div {
  display: grid;
  grid-template-columns: 62px 1fr;
  align-items: center;
  gap: 8px;
}
.weak-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
}
.recommend-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.recommend-card {
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}
.recommend-card p {
  margin: 6px 0 0;
  color: var(--text-secondary);
  line-height: 1.6;
}
:deep(.el-select) {
  width: 100%;
}
@media (max-width: 1000px) {
  .card-header,
  .compact-row,
  .import-actions {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>
