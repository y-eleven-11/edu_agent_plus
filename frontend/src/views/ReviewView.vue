<template>
  <div class="review-view">
    <section class="review-header">
      <div>
        <h1>审核中心</h1>
        <p>集中处理低置信度批改结果，确认后会回写审核任务状态。</p>
      </div>
      <div class="header-actions">
        <el-select v-model="status" class="status-select" @change="loadTasks">
          <el-option label="待审核" value="pending" />
          <el-option label="已通过" value="approved" />
          <el-option label="已修改" value="modified" />
          <el-option label="已驳回" value="rejected" />
          <el-option label="全部" value="" />
        </el-select>
        <el-button :icon="Refresh" :loading="loading" @click="loadTasks">刷新</el-button>
      </div>
    </section>

    <el-empty v-if="!tasks.length && !loading" description="暂无审核任务" />

    <div v-else class="task-list">
      <div v-for="task in tasks" :key="task.id" class="task-card">
        <div class="task-main">
          <div class="task-title">
            <el-tag :type="statusType(task.status)" size="small">{{ statusLabel(task.status) }}</el-tag>
            <strong>{{ task.reason || '人工审核任务' }}</strong>
          </div>
          <div class="task-meta">
            <span>对象：{{ objectLabel(task.object_type) }}</span>
            <span>原分数：{{ task.score_before ?? '-' }}</span>
            <span>{{ formatTime(task.created_at) }}</span>
          </div>
          <div v-if="task.feedback" class="task-feedback">{{ task.feedback }}</div>
        </div>
        <div v-if="task.status === 'pending'" class="task-actions">
          <el-button type="success" plain @click="submitReview(task, 'approve')">通过</el-button>
          <el-button type="warning" plain @click="openModify(task)">改分</el-button>
          <el-button type="danger" plain @click="submitReview(task, 'reject')">驳回</el-button>
        </div>
      </div>
    </div>

    <el-dialog v-model="modifyDialogVisible" title="调整分数" width="460px">
      <el-form :model="modifyForm" label-position="top">
        <el-form-item label="分数">
          <el-slider v-model="modifyForm.score" :max="100" show-input />
        </el-form-item>
        <el-form-item label="审核意见">
          <el-input v-model="modifyForm.comment" type="textarea" :rows="4" placeholder="说明调整原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="modifyDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitModify">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { confirmGrade, getReviewTasks } from '@/api/homework'

const loading = ref(false)
const status = ref('pending')
const tasks = ref([])
const modifyDialogVisible = ref(false)
const activeTask = ref(null)
const modifyForm = reactive({ score: 0, comment: '' })

async function loadTasks() {
  loading.value = true
  try {
    const res = await getReviewTasks(status.value)
    tasks.value = res.items || []
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '审核任务加载失败')
  } finally {
    loading.value = false
  }
}

async function submitReview(task, action, score, comment = '') {
  if (!task.thread_id) {
    ElMessage.error('缺少会话ID，无法续跑审核')
    return
  }
  try {
    await confirmGrade(task.thread_id, {
      action,
      score,
      comment,
    })
    ElMessage.success('审核已提交')
    await loadTasks()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '审核提交失败')
  }
}

function openModify(task) {
  activeTask.value = task
  modifyForm.score = task.score_before || 0
  modifyForm.comment = ''
  modifyDialogVisible.value = true
}

async function submitModify() {
  if (!activeTask.value) return
  await submitReview(activeTask.value, 'modify', modifyForm.score, modifyForm.comment)
  modifyDialogVisible.value = false
}

function statusLabel(value) {
  return {
    pending: '待审核',
    approved: '已通过',
    modified: '已修改',
    rejected: '已驳回',
  }[value] || value
}

function statusType(value) {
  return {
    pending: 'warning',
    approved: 'success',
    modified: 'primary',
    rejected: 'danger',
  }[value] || 'info'
}

function objectLabel(value) {
  return {
    submission: '作业批改',
    exam: '试卷批改',
    course_plan: '课程方案',
    question_set: '题集',
  }[value] || value
}

function formatTime(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

onMounted(loadTasks)
</script>

<style scoped>
.review-view {
  max-width: 1080px;
  margin: 0 auto;
}
.review-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}
.review-header h1 {
  font-size: 24px;
  margin-bottom: 6px;
}
.review-header p {
  color: var(--text-secondary);
  font-size: 13px;
}
.header-actions {
  display: flex;
  gap: 10px;
}
.status-select {
  width: 140px;
}
.task-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.task-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px;
  background: var(--bg-card);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
}
.task-main {
  min-width: 0;
}
.task-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.task-title strong {
  font-size: 15px;
}
.task-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  color: var(--text-secondary);
  font-size: 13px;
}
.task-feedback {
  margin-top: 10px;
  color: var(--text-secondary);
  font-size: 13px;
}
.task-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}
</style>
