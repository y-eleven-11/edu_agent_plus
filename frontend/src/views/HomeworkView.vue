<template>
  <div class="homework-view">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>批改信息</span>
          </template>
          <el-form :model="form" label-position="top" class="grade-form">
            <el-form-item label="科目">
              <el-select v-model="form.subject" placeholder="选择科目">
                <el-option label="Python" value="Python" />
                <el-option label="数学" value="math" />
                <el-option label="语文" value="chinese" />
                <el-option label="英语" value="english" />
              </el-select>
            </el-form-item>
            <el-form-item label="题目">
              <el-input
                v-model="form.question"
                type="textarea"
                :rows="5"
                placeholder="请输入题目内容"
              />
            </el-form-item>
            <el-form-item label="学生答案">
              <el-input
                v-model="form.student_answer"
                type="textarea"
                :rows="7"
                placeholder="请输入学生答案"
              />
            </el-form-item>
            <el-form-item label="标准答案">
              <el-input
                v-model="form.standard_answer"
                type="textarea"
                :rows="4"
                placeholder="可选，用于提升批改一致性"
              />
            </el-form-item>
          </el-form>
          <el-button
            type="primary"
            class="grade-btn"
            :loading="loading"
            @click="handleGrade"
          >
            开始批改
          </el-button>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card v-if="result">
          <template #header>
            <span>批改结果</span>
            <el-tag v-if="result.confidence !== undefined" :type="confidenceTagType" class="confidence-tag">
              置信度 {{ (result.confidence * 100).toFixed(1) }}%
            </el-tag>
          </template>

          <div class="result-section">
            <h4>总分</h4>
            <div class="score-display">{{ result.total_score }} <span class="score-total">/ 100</span></div>
          </div>

          <el-divider />

          <div class="result-section">
            <h4>详细反馈</h4>
            <MarkdownRenderer :content="result.overall_feedback" />
          </div>

          <el-divider />

          <div class="result-section">
            <h4>各维度评分</h4>
            <el-table :data="dimensionScores" border style="width: 100%">
              <el-table-column prop="dimension" label="维度" />
              <el-table-column prop="score" label="得分" width="80" />
              <el-table-column prop="feedback" label="评语" />
            </el-table>
          </div>

          <template v-if="result.suggestions?.length">
            <el-divider />
            <div class="result-section">
              <h4>改进建议</h4>
              <ul class="suggestion-list">
                <li v-for="item in result.suggestions" :key="item">{{ item }}</li>
              </ul>
            </div>
          </template>

          <div v-if="result.confidence !== undefined && result.confidence < 0.7" class="review-alert">
            <el-alert
              title="低置信度警告"
              type="warning"
              description="AI 对该批改结果的置信度较低，建议教师人工审核。"
              show-icon
              :closable="false"
            />
            <el-button type="warning" plain class="review-btn" @click="showReviewDialog = true">
              人工审核
            </el-button>
          </div>
        </el-card>

        <el-empty v-else description="提交作业后将显示批改结果" />
      </el-col>
    </el-row>

    <el-card class="history-card">
      <template #header>
        <div class="history-header">
          <span>最近批改记录</span>
          <el-button text type="primary" @click="$router.push('/review')">查看审核中心</el-button>
        </div>
      </template>
      <el-empty v-if="!history.length" :image-size="64" description="暂无批改记录" />
      <div v-else class="history-list">
        <div v-for="item in history.slice(0, 5)" :key="item.id" class="history-row">
          <div>
            <strong>{{ item.feedback || '作业批改记录' }}</strong>
            <span>{{ formatTime(item.updated_at) }}</span>
          </div>
          <div class="history-score">
            <el-tag :type="item.status === 'review_required' ? 'warning' : 'success'" size="small">
              {{ item.status === 'review_required' ? '待审核' : '已批改' }}
            </el-tag>
            <strong>{{ item.total_score ?? '-' }} 分</strong>
            <el-button text type="primary" @click="openGradeDetail(item.id)">详情</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="showReviewDialog" title="人工审核" width="600px">
      <el-form :model="reviewForm" label-width="100px">
        <el-form-item label="调整分数">
          <el-slider v-model="reviewForm.score" :max="100" show-stops />
        </el-form-item>
        <el-form-item label="审核意见">
          <el-input v-model="reviewForm.comment" type="textarea" :rows="4" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showReviewDialog = false">取消</el-button>
        <el-button type="primary" @click="submitReview">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="批改详情" width="760px">
      <template v-if="gradeDetail">
        <div class="detail-score">
          <strong>{{ gradeDetail.total_score ?? '-' }}</strong>
          <span>总分</span>
          <el-tag :type="gradeDetail.status === 'review_required' ? 'warning' : 'success'">
            {{ gradeDetail.status === 'review_required' ? '待审核' : '已批改' }}
          </el-tag>
        </div>
        <el-divider />
        <div class="result-section">
          <h4>学生答案</h4>
          <MarkdownRenderer :content="gradeDetail.content" />
        </div>
        <el-divider />
        <div class="result-section">
          <h4>反馈</h4>
          <MarkdownRenderer :content="gradeDetail.feedback" />
        </div>
        <el-divider />
        <div class="result-section">
          <h4>评分维度</h4>
          <el-table :data="gradeDetail.rubric_items || []" border>
            <el-table-column prop="dimension" label="维度" />
            <el-table-column prop="score" label="得分" width="90" />
            <el-table-column prop="feedback" label="评语" />
          </el-table>
        </div>
        <template v-if="gradeDetail.suggestions?.length">
          <el-divider />
          <div class="result-section">
            <h4>改进建议</h4>
            <ul class="suggestion-list">
              <li v-for="item in gradeDetail.suggestions" :key="item">{{ item }}</li>
            </ul>
          </div>
        </template>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { gradeHomework, confirmGrade, getGradeDetail, getGradeHistory } from '@/api/homework'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'

const form = reactive({
  subject: 'Python',
  question: '',
  student_answer: '',
  standard_answer: '',
})

const loading = ref(false)
const result = ref(null)
const history = ref([])
const showReviewDialog = ref(false)
const detailDialogVisible = ref(false)
const gradeDetail = ref(null)
const reviewForm = reactive({ score: 0, comment: '' })

const confidenceTagType = computed(() => {
  const c = result.value?.confidence ?? 1
  if (c >= 0.9) return 'success'
  if (c >= 0.7) return 'warning'
  return 'danger'
})

const dimensionScores = computed(() => result.value?.rubric_items || [])

async function handleGrade() {
  if (!form.question.trim() || !form.student_answer.trim()) {
    ElMessage.warning('请填写题目和学生答案')
    return
  }
  loading.value = true
  try {
    const res = await gradeHomework({
      subject: form.subject,
      question: form.question,
      student_answer: form.student_answer,
      standard_answer: form.standard_answer,
    })
    result.value = res
    reviewForm.score = res.total_score || 0
    reviewForm.comment = ''
    await loadHistory()
    ElMessage.success('批改完成')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '批改失败')
  } finally {
    loading.value = false
  }
}

async function submitReview() {
  if (!result.value?.thread_id) {
    ElMessage.error('缺少审核所需的会话ID')
    return
  }
  try {
    await confirmGrade(result.value.thread_id, {
      score: reviewForm.score,
      comment: reviewForm.comment,
    })
    showReviewDialog.value = false
    ElMessage.success('审核已提交')
    result.value.total_score = reviewForm.score
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '提交失败')
  }
}

async function loadHistory() {
  try {
    const res = await getGradeHistory()
    history.value = res.items || []
  } catch (err) {
    console.warn('load grade history failed:', err)
  }
}

async function openGradeDetail(id) {
  try {
    gradeDetail.value = await getGradeDetail(id)
    detailDialogVisible.value = true
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '批改详情加载失败')
  }
}

function formatTime(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}

onMounted(() => {
  loadHistory()
})
</script>

<style scoped>
.homework-view {
  padding-bottom: 20px;
}
.grade-form :deep(.el-select) {
  width: 100%;
}
.grade-btn {
  margin-top: 16px;
  width: 100%;
}
.result-section h4 {
  margin: 0 0 8px;
  font-size: 14px;
  color: #64748b;
}
.score-display {
  font-size: 36px;
  font-weight: 700;
  color: #409eff;
}
.score-total {
  font-size: 18px;
  color: #94a3b8;
  font-weight: 400;
}
.confidence-tag {
  margin-left: 12px;
}
.review-alert {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.review-btn {
  align-self: flex-start;
}
.suggestion-list {
  margin: 0;
  padding-left: 20px;
  color: #334155;
  line-height: 1.8;
}
.history-card {
  margin-top: 18px;
}
.history-header,
.history-row,
.history-score {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.history-score {
  flex-shrink: 0;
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
.history-row > div:first-child {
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
.detail-score {
  display: flex;
  align-items: center;
  gap: 12px;
}
.detail-score strong {
  font-size: 34px;
  color: var(--primary);
}
.detail-score span {
  color: var(--text-secondary);
}
</style>
