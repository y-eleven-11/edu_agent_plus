<template>
  <div class="course-view">
    <el-row :gutter="18">
      <el-col :span="10">
        <el-card class="panel">
          <template #header>
            <span>课程方案生成</span>
          </template>
          <el-form :model="courseForm" label-position="top">
            <el-form-item label="科目">
              <el-input v-model="courseForm.subject" placeholder="例如：Python" />
            </el-form-item>
            <el-form-item label="主题">
              <el-input v-model="courseForm.topic" placeholder="例如：函数与模块" />
            </el-form-item>
            <el-form-item label="目标受众">
              <el-input v-model="courseForm.target_audience" placeholder="例如：零基础学员" />
            </el-form-item>
            <el-form-item label="课时">
              <el-input v-model="courseForm.duration" placeholder="例如：45 分钟、2 课时" />
            </el-form-item>
            <el-form-item label="教学目标">
              <el-input v-model="courseForm.objectives" type="textarea" :rows="3" placeholder="希望学生掌握什么、完成什么" />
            </el-form-item>
          </el-form>

          <div class="upload-section">
            <el-upload :auto-upload="false" :show-file-list="false" accept=".pdf,.docx,.doc,.md" :on-change="handleFileSelect" drag>
              <el-icon size="30"><UploadFilled /></el-icon>
              <div class="upload-text">上传参考文档</div>
              <div class="upload-hint">PDF / Word / Markdown，最大 10MB</div>
            </el-upload>
            <div v-if="uploadedFile" class="uploaded-file">
              <el-icon><Document /></el-icon>
              <span>{{ uploadedFile.name }}</span>
              <el-button text type="danger" @click="removeFile">移除</el-button>
            </div>
          </div>

          <el-button type="primary" class="wide-btn" :loading="loading" @click="handleDesign">生成课程方案</el-button>
        </el-card>
      </el-col>

      <el-col :span="14">
        <el-card v-if="currentPlan" class="panel">
          <template #header>
            <div class="card-header">
              <span>课程方案，可编辑后保存</span>
              <el-tag v-if="currentPlan.status === 'collecting'" type="warning">信息待补充</el-tag>
            </div>
          </template>

          <PlanEditor v-model="currentPlan" />

          <div class="result-actions">
            <el-checkbox v-model="currentPlan.favorite">收藏</el-checkbox>
            <span class="fill"></span>
            <el-button @click="copyCurrent">复制</el-button>
            <el-button @click="downloadCurrent">导出 MD</el-button>
            <el-button type="primary" :loading="savingCurrent" @click="saveCurrent">保存修改</el-button>
          </div>
        </el-card>
        <el-empty v-else description="填写课程信息后生成方案" />
      </el-col>
    </el-row>

    <el-card class="panel history-card">
      <template #header>
        <div class="card-header">
          <span>课程方案历史</span>
          <span class="muted">{{ history.length }} 条</span>
        </div>
      </template>

      <div class="filters">
        <el-input v-model="filters.keyword" clearable placeholder="搜索标题、主题、受众、内容" @keyup.enter="loadHistory" />
        <el-checkbox v-model="filters.favorite">只看收藏</el-checkbox>
        <el-button type="primary" @click="loadHistory">查询</el-button>
      </div>

      <el-empty v-if="!history.length" :image-size="64" description="暂无课程方案" />
      <div v-else class="history-list">
        <div v-for="item in history" :key="item.id" class="history-row">
          <button class="history-main" @click="openCourseDetail(item.id)">
            <strong>{{ item.title }}</strong>
            <span>{{ item.subject }} · {{ item.topic || '未填写主题' }} · {{ item.duration || '未填写课时' }} · {{ formatTime(item.updated_at) }}</span>
          </button>
          <div class="row-actions">
            <el-tag type="info" size="small">{{ item.subject }}</el-tag>
            <el-button text @click="toggleFavorite(item)">{{ item.favorite ? '取消收藏' : '收藏' }}</el-button>
            <el-button text type="primary" @click="regenerateFrom(item)">重生成</el-button>
            <el-button text type="danger" @click="removeHistory(item)">删除</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="detailDialogVisible" :title="courseDetail?.title || '课程方案详情'" width="900px">
      <div v-if="detailLoading" class="detail-loading">正在加载课程方案...</div>
      <template v-else-if="courseDetail">
        <PlanEditor v-model="courseDetail" />
        <div class="result-actions">
          <el-checkbox v-model="courseDetail.favorite">收藏</el-checkbox>
          <span class="fill"></span>
          <el-button @click="copyDetail">复制</el-button>
          <el-button @click="downloadDetail">导出 MD</el-button>
          <el-button type="primary" :loading="detailSaving" @click="saveDetail">保存</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, defineComponent, h, onMounted, reactive, ref, resolveComponent } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, UploadFilled } from '@element-plus/icons-vue'
import {
  deleteCourseDetail,
  designCourse,
  getCourseDetail,
  getCourseHistory,
  updateCourseDetail,
  uploadDocument,
} from '@/api/course'

const PlanEditor = defineComponent({
  props: { modelValue: { type: Object, required: true } },
  emits: ['update:modelValue'],
  setup(props, { emit }) {
    const ElCol = resolveComponent('el-col')
    const ElForm = resolveComponent('el-form')
    const ElFormItem = resolveComponent('el-form-item')
    const ElInput = resolveComponent('el-input')
    const ElRow = resolveComponent('el-row')
    const item = computed({
      get: () => props.modelValue,
      set: (value) => emit('update:modelValue', value),
    })
    const update = (key, value) => {
      item.value[key] = value
      emit('update:modelValue', item.value)
    }
    const textarea = (key, rows = 3) => h(ElInput, {
      modelValue: listToText(item.value[key]),
      type: 'textarea',
      rows,
      'onUpdate:modelValue': (value) => update(key, textToList(value)),
    })
    return () => h(ElForm, { labelWidth: '88px' }, () => [
      h(ElRow, { gutter: 12 }, () => [
        h(ElCol, { span: 12 }, () => h(ElFormItem, { label: '标题' }, () => h(ElInput, { modelValue: item.value.title, 'onUpdate:modelValue': (v) => update('title', v) }))),
        h(ElCol, { span: 6 }, () => h(ElFormItem, { label: '科目' }, () => h(ElInput, { modelValue: item.value.subject, 'onUpdate:modelValue': (v) => update('subject', v) }))),
        h(ElCol, { span: 6 }, () => h(ElFormItem, { label: '课时' }, () => h(ElInput, { modelValue: item.value.duration, 'onUpdate:modelValue': (v) => update('duration', v) }))),
      ]),
      h(ElFormItem, { label: '主题' }, () => h(ElInput, { modelValue: item.value.topic, 'onUpdate:modelValue': (v) => update('topic', v) })),
      h(ElFormItem, { label: '受众' }, () => h(ElInput, { modelValue: item.value.target_audience, 'onUpdate:modelValue': (v) => update('target_audience', v) })),
      h(ElFormItem, { label: '目标' }, () => textarea('objectives', 3)),
      h(ElFormItem, { label: '大纲' }, () => textarea('outline', 5)),
      h(ElFormItem, { label: '材料' }, () => textarea('materials', 3)),
      h(ElFormItem, { label: '评估' }, () => h(ElInput, { modelValue: item.value.assessment, type: 'textarea', rows: 3, 'onUpdate:modelValue': (v) => update('assessment', v) })),
      h(ElFormItem, { label: '备注' }, () => h(ElInput, { modelValue: item.value.notes, type: 'textarea', rows: 2, 'onUpdate:modelValue': (v) => update('notes', v) })),
      h(ElFormItem, { label: '全文' }, () => h(ElInput, { modelValue: item.value.content, type: 'textarea', rows: 8, 'onUpdate:modelValue': (v) => update('content', v) })),
    ])
  },
})

const courseForm = reactive({
  subject: 'Python',
  topic: '',
  target_audience: '',
  duration: '',
  objectives: '',
})
const filters = reactive({ keyword: '', favorite: false })
const loading = ref(false)
const savingCurrent = ref(false)
const detailSaving = ref(false)
const detailLoading = ref(false)
const currentPlan = ref(null)
const history = ref([])
const detailDialogVisible = ref(false)
const courseDetail = ref(null)
const uploadedFile = ref(null)
const documentContent = ref('')

async function handleDesign() {
  if (!courseForm.subject.trim() || !courseForm.topic.trim()) {
    ElMessage.warning('请至少填写科目和主题')
    return
  }
  loading.value = true
  try {
    const res = await designCourse({
      ...courseForm,
      document_content: documentContent.value || undefined,
    })
    currentPlan.value = normalizePlan({
      id: res.course_plan_id,
      title: courseForm.topic,
      subject: res.subject || courseForm.subject,
      topic: res.topic || courseForm.topic,
      target_audience: courseForm.target_audience,
      duration: courseForm.duration,
      objectives: textToList(courseForm.objectives),
      outline: [],
      materials: [],
      assessment: '',
      notes: '',
      content: res.content || '',
      status: res.status,
      favorite: false,
    })
    if (res.course_plan_id) {
      const detail = await getCourseDetail(res.course_plan_id)
      currentPlan.value = normalizePlan(detail)
    }
    await loadHistory()
    ElMessage.success(res.status === 'completed' ? '课程方案已生成' : '请补充缺失信息')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '生成失败')
  } finally {
    loading.value = false
  }
}

function normalizePlan(plan) {
  return {
    ...plan,
    favorite: !!plan.favorite,
    objectives: Array.isArray(plan.objectives) ? plan.objectives : textToList(plan.objectives),
    outline: Array.isArray(plan.outline) ? plan.outline : textToList(plan.outline),
    materials: Array.isArray(plan.materials) ? plan.materials : textToList(plan.materials),
    assessment: plan.assessment || '',
    notes: plan.notes || '',
    content: plan.content || '',
  }
}

async function saveCurrent() {
  if (!currentPlan.value?.id) {
    ElMessage.warning('缺少课程方案 ID')
    return
  }
  savingCurrent.value = true
  try {
    currentPlan.value = normalizePlan(await updateCourseDetail(currentPlan.value.id, payloadFrom(currentPlan.value)))
    await loadHistory()
    ElMessage.success('课程方案已保存')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    savingCurrent.value = false
  }
}

async function loadHistory() {
  const res = await getCourseHistory({
    keyword: filters.keyword || undefined,
    favorite: filters.favorite ? 1 : undefined,
  })
  history.value = res.items || []
}

async function openCourseDetail(id) {
  detailDialogVisible.value = true
  detailLoading.value = true
  courseDetail.value = null
  try {
    courseDetail.value = normalizePlan(await getCourseDetail(id))
  } catch (err) {
    detailDialogVisible.value = false
    ElMessage.error(err.response?.data?.detail || err.message || '课程方案详情加载失败')
  } finally {
    detailLoading.value = false
  }
}

async function saveDetail() {
  if (!courseDetail.value) return
  detailSaving.value = true
  try {
    courseDetail.value = normalizePlan(await updateCourseDetail(courseDetail.value.id, payloadFrom(courseDetail.value)))
    await loadHistory()
    ElMessage.success('课程方案已保存')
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
    topic: item.topic,
    target_audience: item.target_audience,
    duration: item.duration,
    objectives: item.objectives || [],
    outline: item.outline || [],
    materials: item.materials || [],
    assessment: item.assessment,
    notes: item.notes,
    content: item.content,
    favorite: !!item.favorite,
  }
}

async function toggleFavorite(item) {
  await updateCourseDetail(item.id, { favorite: !item.favorite })
  item.favorite = item.favorite ? 0 : 1
  ElMessage.success(item.favorite ? '已收藏' : '已取消收藏')
}

async function regenerateFrom(item) {
  const detail = await getCourseDetail(item.id)
  courseForm.subject = detail.subject || 'Python'
  courseForm.topic = detail.topic || detail.title || ''
  courseForm.target_audience = detail.target_audience || ''
  courseForm.duration = detail.duration || ''
  courseForm.objectives = listToText(detail.objectives)
  handleDesign()
}

async function removeHistory(item) {
  await ElMessageBox.confirm(`确定删除「${item.title}」吗？`, '删除课程方案', { type: 'warning' })
  await deleteCourseDetail(item.id)
  await loadHistory()
  if (courseDetail.value?.id === item.id) detailDialogVisible.value = false
  ElMessage.success('已删除')
}

async function handleFileSelect(file) {
  const rawFile = file.raw
  if (!rawFile) return
  if (rawFile.size > 10 * 1024 * 1024) {
    ElMessage.error('文件大小超过 10MB 限制')
    return
  }
  const res = await uploadDocument(rawFile)
  uploadedFile.value = { name: rawFile.name, size: rawFile.size }
  documentContent.value = res.content
  ElMessage.success(`已解析文档：${res.word_count} 字`)
}

function removeFile() {
  uploadedFile.value = null
  documentContent.value = ''
}

function buildMarkdown(item) {
  const lines = [
    `# ${item.title || '课程方案'}`,
    '',
    `- 科目：${item.subject || '-'}`,
    `- 主题：${item.topic || '-'}`,
    `- 目标受众：${item.target_audience || '-'}`,
    `- 课时：${item.duration || '-'}`,
    '',
  ]
  appendList(lines, '教学目标', item.objectives)
  appendList(lines, '课程大纲', item.outline, true)
  appendList(lines, '教学材料', item.materials)
  if (item.assessment) lines.push('## 评估方式', '', item.assessment, '')
  if (item.notes) lines.push('## 备注', '', item.notes, '')
  if (item.content) lines.push('## 完整方案', '', item.content, '')
  return lines.join('\n').trim() + '\n'
}

function appendList(lines, title, items, ordered = false) {
  const list = Array.isArray(items) ? items : textToList(items)
  if (!list.length) return
  lines.push(`## ${title}`, '')
  list.forEach((item, index) => lines.push(ordered ? `${index + 1}. ${item}` : `- ${item}`))
  lines.push('')
}

async function copyCurrent() {
  await navigator.clipboard.writeText(buildMarkdown(currentPlan.value))
  ElMessage.success('课程方案已复制')
}

function downloadCurrent() {
  downloadText(buildMarkdown(currentPlan.value), `${currentPlan.value.title || '课程方案'}.md`)
}

async function copyDetail() {
  await navigator.clipboard.writeText(buildMarkdown(courseDetail.value))
  ElMessage.success('课程方案已复制')
}

function downloadDetail() {
  downloadText(buildMarkdown(courseDetail.value), `${courseDetail.value.title || '课程方案'}.md`)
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

function textToList(value) {
  if (Array.isArray(value)) return value
  return String(value || '').split('\n').map((item) => item.trim()).filter(Boolean)
}

function listToText(value) {
  return Array.isArray(value) ? value.join('\n') : String(value || '')
}

function sanitizeFilename(value) {
  return String(value).trim().replace(/[\\/:*?"<>|]/g, '_') || '课程方案.md'
}

function formatTime(value) {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : ''
}

onMounted(loadHistory)
</script>

<style scoped>
.course-view {
  padding-bottom: 20px;
}
.panel {
  border-radius: 12px;
}
.wide-btn {
  width: 100%;
}
.card-header,
.filters,
.result-actions,
.history-row,
.row-actions,
.uploaded-file {
  display: flex;
  align-items: center;
  gap: 10px;
}
.card-header,
.result-actions,
.history-row {
  justify-content: space-between;
}
.upload-section {
  margin-bottom: 16px;
}
.upload-section :deep(.el-upload-dragger) {
  padding: 16px;
}
.upload-text {
  color: var(--text-secondary);
}
.upload-hint,
.muted {
  color: var(--text-muted);
  font-size: 12px;
}
.uploaded-file {
  margin-top: 8px;
  padding: 8px 10px;
  border: 1px solid #e1f3d8;
  border-radius: var(--radius-sm);
  background: #f0f9eb;
}
.history-card {
  margin-top: 18px;
}
.filters {
  margin-bottom: 14px;
}
.filters .el-input {
  max-width: 360px;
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
.result-actions {
  margin-top: 14px;
}
.detail-loading {
  padding: 32px 0;
  color: var(--text-muted);
  text-align: center;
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
