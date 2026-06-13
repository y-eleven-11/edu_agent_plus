<template>
  <div class="student-space">
    <section class="student-header">
      <div>
        <h3>{{ profile?.student_name || userStore.userInfo.username }}</h3>
        <p>{{ profile?.class_name || '学生学习空间' }} · {{ profile?.class_subject || '课程' }}</p>
      </div>
      <el-button @click="loadAll">刷新</el-button>
    </section>

    <section class="workspace">
      <el-card shadow="never" class="assignments-panel">
        <template #header>
          <div class="panel-header">
            <span>在线答题与自动提交</span>
            <el-tag>{{ assignments.length }} 份作业</el-tag>
          </div>
        </template>
        <div class="assignment-list">
          <button
            v-for="item in assignments"
            :key="item.id"
            class="assignment-item"
            :class="{ active: selectedAssignment?.id === item.id }"
            @click="selectAssignment(item)"
          >
            <strong>{{ item.title }}</strong>
            <span>{{ item.subject }} · {{ statusText(item.submission_status) }}</span>
            <small v-if="item.total_score !== null && item.total_score !== undefined">得分：{{ item.total_score }}</small>
          </button>
          <el-empty v-if="!assignments.length" description="暂无已发布作业" />
        </div>
      </el-card>

      <el-card shadow="never" class="answer-panel">
        <template #header>
          <div class="panel-header">
            <span>{{ selectedAssignment ? selectedAssignment.title : '选择作业开始答题' }}</span>
            <el-tag v-if="selectedAssignment" type="info">{{ selectedAssignment?.due_at || '无截止时间' }}</el-tag>
          </div>
        </template>
        <el-alert
          v-if="!selectedAssignment"
          title="左侧选择一份作业后，可以在线填写答案并提交。"
          type="info"
          :closable="false"
        />
        <template v-else>
          <div class="question-box">
            <h4>题目</h4>
            <p>{{ selectedAssignment.question }}</p>
          </div>
          <el-input
            v-model="answer"
            type="textarea"
            :rows="9"
            placeholder="在这里输入你的答案，提交后教师端可批量 AI 批改。"
          />
          <div class="actions">
            <el-button type="primary" :loading="submitting" @click="submitAnswer">提交答案</el-button>
            <el-button @click="copyQuestion">复制题目</el-button>
          </div>
          <div v-if="selectedAssignment.feedback || selectedAssignment.review_feedback" class="feedback-box">
            <h4>教师反馈</h4>
            <p>{{ selectedAssignment.feedback || '暂无 AI 反馈' }}</p>
            <p v-if="selectedAssignment.review_feedback" class="review-text">{{ selectedAssignment.review_feedback }}</p>
          </div>
        </template>
      </el-card>

      <el-card shadow="never" class="feedback-panel">
        <template #header>
          <div class="panel-header">
            <span>反馈与推荐</span>
            <el-button size="small" @click="loadFeedback">刷新</el-button>
          </div>
        </template>
        <el-tabs v-model="rightTab">
          <el-tab-pane label="批改反馈" name="feedback">
            <div class="feedback-list">
              <div v-for="item in submissions" :key="item.id" class="feedback-item">
                <div class="feedback-title">
                  <strong>{{ item.assignment_title }}</strong>
                  <el-tag :type="scoreTag(item.total_score)">{{ item.total_score ?? '待批改' }}</el-tag>
                </div>
                <p>{{ item.feedback || '答案已提交，等待批改。' }}</p>
                <ul v-if="item.suggestions?.length">
                  <li v-for="suggestion in item.suggestions" :key="suggestion">{{ suggestion }}</li>
                </ul>
              </div>
              <el-empty v-if="!submissions.length" description="暂无反馈" />
            </div>
          </el-tab-pane>
          <el-tab-pane label="练习推荐" name="recommendations">
            <div class="recommendation-list">
              <div v-for="item in recommendations" :key="item.title" class="recommendation-item">
                <strong>{{ item.title }}</strong>
                <span>{{ item.target }}</span>
                <p>{{ item.prompt }}</p>
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-card>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import {
  getStudentAssignments,
  getStudentProfile,
  getStudentRecommendations,
  getStudentSubmissions,
  submitStudentAssignment,
} from '@/api/collaboration'

const userStore = useUserStore()
const profile = ref(null)
const assignments = ref([])
const submissions = ref([])
const recommendations = ref([])
const selectedAssignment = ref(null)
const answer = ref('')
const submitting = ref(false)
const rightTab = ref('feedback')

async function loadAll() {
  await Promise.all([loadProfile(), loadAssignments(), loadFeedback()])
}

async function loadProfile() {
  const res = await getStudentProfile()
  profile.value = res.profile
}

async function loadAssignments() {
  const res = await getStudentAssignments()
  assignments.value = res.items || []
  if (!selectedAssignment.value && assignments.value.length) {
    selectAssignment(assignments.value[0])
  }
}

async function loadFeedback() {
  const [submissionRes, recommendationRes] = await Promise.all([
    getStudentSubmissions(),
    getStudentRecommendations(),
  ])
  submissions.value = submissionRes.items || []
  recommendations.value = recommendationRes.items || []
}

function selectAssignment(item) {
  selectedAssignment.value = item
  const existing = submissions.value.find(submission => submission.assignment_id === item.id)
  answer.value = existing?.answer || ''
}

async function submitAnswer() {
  if (!answer.value.trim()) {
    ElMessage.warning('请先填写答案')
    return
  }
  submitting.value = true
  try {
    await submitStudentAssignment(selectedAssignment.value.id, { answer: answer.value })
    ElMessage.success('答案已自动提交')
    selectedAssignment.value.submission_status = 'pending'
    await Promise.all([loadAssignments(), loadFeedback()])
  } finally {
    submitting.value = false
  }
}

async function copyQuestion() {
  await navigator.clipboard.writeText(selectedAssignment.value.question)
  ElMessage.success('题目已复制')
}

function statusText(status) {
  const map = {
    pending: '已提交待批改',
    graded: '已批改',
    review_required: '待复核',
    reviewed: '已复核',
  }
  return map[status] || '未提交'
}

function scoreTag(score) {
  if (score === null || score === undefined) return 'info'
  if (score >= 85) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

onMounted(loadAll)
</script>

<style scoped>
.student-space {
  min-height: 100%;
}

.student-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
  padding: 18px 20px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: #fff;
}

.student-header h3 {
  margin: 0 0 6px;
  font-size: 22px;
}

.student-header p {
  margin: 0;
  color: var(--text-secondary);
}

.workspace {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr) 360px;
  gap: 16px;
  align-items: start;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 700;
}

.assignment-list,
.feedback-list,
.recommendation-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.assignment-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
  width: 100%;
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: #fff;
  text-align: left;
  cursor: pointer;
}

.assignment-item.active {
  border-color: var(--primary);
  background: #eef2ff;
}

.assignment-item span,
.assignment-item small {
  color: var(--text-secondary);
}

.question-box,
.feedback-box,
.feedback-item,
.recommendation-item {
  padding: 14px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: #f8fafc;
}

.question-box {
  margin-bottom: 12px;
}

.question-box h4,
.feedback-box h4 {
  margin: 0 0 8px;
}

.question-box p,
.feedback-box p,
.feedback-item p,
.recommendation-item p {
  margin: 0;
  line-height: 1.7;
  white-space: pre-wrap;
}

.actions {
  display: flex;
  gap: 10px;
  margin: 12px 0;
}

.feedback-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
}

.feedback-item ul {
  margin: 10px 0 0;
  padding-left: 18px;
  color: var(--text-secondary);
}

.review-text {
  margin-top: 8px !important;
  color: var(--primary);
}

.recommendation-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.recommendation-item span {
  color: var(--primary);
  font-size: 13px;
}

@media (max-width: 1180px) {
  .workspace {
    grid-template-columns: 1fr;
  }
}
</style>
