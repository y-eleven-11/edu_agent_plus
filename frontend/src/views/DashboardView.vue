<template>
  <div class="dashboard">
    <section class="dashboard-header">
      <div>
        <h1>今天的教学工作台</h1>
        <p>{{ userStore.userInfo.username || '老师' }}，这里汇总最近生成、批改和待审核的教学成果。</p>
      </div>
      <el-button type="primary" :icon="Refresh" :loading="loading" @click="loadDashboard">
        刷新
      </el-button>
    </section>

    <section class="metric-grid">
      <div
        v-for="item in metrics"
        :key="item.label"
        class="metric-card"
        @click="$router.push(item.path)"
      >
        <div class="metric-icon" :class="item.tone">
          <el-icon><component :is="item.icon" /></el-icon>
        </div>
        <div>
          <div class="metric-value">{{ item.value }}</div>
          <div class="metric-label">{{ item.label }}</div>
        </div>
      </div>
    </section>

    <section class="work-grid">
      <div class="panel review-panel">
        <div class="panel-header">
          <div>
            <h2>待审核</h2>
            <p>低置信度批改会自动进入这里</p>
          </div>
          <el-button text type="primary" @click="$router.push('/review')">查看全部</el-button>
        </div>
        <el-empty v-if="!reviewTasks.length" :image-size="72" description="暂无待审核任务" />
        <div v-else class="review-list">
          <div v-for="item in reviewTasks.slice(0, 4)" :key="item.id" class="review-item">
            <div class="review-main">
              <strong>{{ item.reason || '需要人工确认' }}</strong>
              <span>{{ formatTime(item.created_at) }}</span>
            </div>
            <el-tag type="warning" size="small">{{ item.score_before ?? '-' }} 分</el-tag>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div>
            <h2>最近批改</h2>
            <p>学生提交与 AI 反馈记录</p>
          </div>
          <el-button text type="primary" @click="$router.push('/homework')">去批改</el-button>
        </div>
        <el-empty v-if="!gradeItems.length" :image-size="72" description="暂无批改记录" />
        <div v-else class="compact-list">
          <div v-for="item in gradeItems.slice(0, 5)" :key="item.id" class="compact-row">
            <div>
              <strong>{{ item.feedback || '作业批改记录' }}</strong>
              <span>{{ formatTime(item.updated_at) }}</span>
            </div>
            <el-tag :type="item.status === 'review_required' ? 'warning' : 'success'" size="small">
              {{ item.total_score ?? '-' }} 分
            </el-tag>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div>
            <h2>最近题集</h2>
            <p>已沉淀的 AI 出题结果</p>
          </div>
          <el-button text type="primary" @click="$router.push('/question')">去出题</el-button>
        </div>
        <el-empty v-if="!questionItems.length" :image-size="72" description="暂无题集" />
        <div v-else class="compact-list">
          <div v-for="item in questionItems.slice(0, 5)" :key="item.id" class="compact-row">
            <div>
              <strong>{{ item.title }}</strong>
              <span>{{ item.question_count }} 题 · {{ formatTime(item.updated_at) }}</span>
            </div>
            <el-tag size="small">{{ difficultyLabel(item.difficulty) }}</el-tag>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <div>
            <h2>课程方案</h2>
            <p>最近保存的课程设计成果</p>
          </div>
          <el-button text type="primary" @click="$router.push('/course')">去设计</el-button>
        </div>
        <el-empty v-if="!courseItems.length" :image-size="72" description="暂无课程方案" />
        <div v-else class="compact-list">
          <div v-for="item in courseItems.slice(0, 5)" :key="item.id" class="compact-row">
            <div>
              <strong>{{ item.title }}</strong>
              <span>{{ item.duration || '未填写课时' }} · {{ formatTime(item.updated_at) }}</span>
            </div>
            <el-tag type="info" size="small">{{ item.subject }}</el-tag>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Collection, EditPen, Notebook, Refresh, WarningFilled } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { getQuestionHistory } from '@/api/question'
import { getGradeHistory, getReviewTasks } from '@/api/homework'
import { getCourseHistory } from '@/api/course'

const userStore = useUserStore()
const loading = ref(false)
const questionItems = ref([])
const gradeItems = ref([])
const courseItems = ref([])
const reviewTasks = ref([])

const metrics = computed(() => [
  { label: '待审核', value: reviewTasks.value.length, path: '/review', icon: WarningFilled, tone: 'warning' },
  { label: '批改记录', value: gradeItems.value.length, path: '/homework', icon: EditPen, tone: 'success' },
  { label: '题集', value: questionItems.value.length, path: '/question', icon: Collection, tone: 'primary' },
  { label: '课程方案', value: courseItems.value.length, path: '/course', icon: Notebook, tone: 'info' },
])

async function loadDashboard() {
  loading.value = true
  try {
    const [questions, grades, courses, reviews] = await Promise.all([
      getQuestionHistory(),
      getGradeHistory(),
      getCourseHistory(),
      getReviewTasks('pending'),
    ])
    questionItems.value = questions.items || []
    gradeItems.value = grades.items || []
    courseItems.value = courses.items || []
    reviewTasks.value = reviews.items || []
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '工作台数据加载失败')
  } finally {
    loading.value = false
  }
}

function formatTime(value) {
  if (!value) return '刚刚'
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

function difficultyLabel(value) {
  return { easy: '简单', medium: '中等', hard: '困难' }[value] || value || '中等'
}

onMounted(loadDashboard)
</script>

<style scoped>
.dashboard {
  max-width: 1180px;
  margin: 0 auto;
}
.dashboard-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}
.dashboard-header h1 {
  font-size: 24px;
  margin-bottom: 6px;
}
.dashboard-header p,
.panel-header p {
  color: var(--text-secondary);
  font-size: 13px;
}
.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}
.metric-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px;
  background: var(--bg-card);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  cursor: pointer;
}
.metric-icon {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 20px;
}
.metric-icon.primary { background: #4f46e5; }
.metric-icon.success { background: #059669; }
.metric-icon.warning { background: #d97706; }
.metric-icon.info { background: #0891b2; }
.metric-value {
  font-size: 24px;
  font-weight: 700;
}
.metric-label {
  color: var(--text-secondary);
  font-size: 13px;
}
.work-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.panel {
  background: var(--bg-card);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  padding: 18px;
  min-height: 280px;
}
.panel-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 14px;
}
.panel-header h2 {
  font-size: 16px;
  margin-bottom: 4px;
}
.review-list,
.compact-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.review-item,
.compact-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}
.review-main,
.compact-row > div {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.review-main strong,
.compact-row strong {
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.review-main span,
.compact-row span {
  font-size: 12px;
  color: var(--text-muted);
}
@media (max-width: 920px) {
  .metric-grid,
  .work-grid {
    grid-template-columns: 1fr;
  }
}
</style>
