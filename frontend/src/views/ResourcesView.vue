<template>
  <div class="resources-view">
    <el-tabs v-model="activeTab" class="resource-tabs">
      <el-tab-pane label="课程结构" name="structure">
        <el-row :gutter="18">
          <el-col :span="8">
            <el-card class="panel">
              <template #header><span>课程管理</span></template>
              <el-form :model="courseForm" label-position="top">
                <el-form-item label="课程名称">
                  <el-input v-model="courseForm.title" placeholder="例如：Python 程序设计" />
                </el-form-item>
                <el-form-item label="科目">
                  <el-input v-model="courseForm.subject" placeholder="Python" />
                </el-form-item>
                <el-form-item label="说明">
                  <el-input v-model="courseForm.description" type="textarea" :rows="3" />
                </el-form-item>
              </el-form>
              <el-button type="primary" class="wide-btn" @click="saveCourse">
                {{ courseForm.id ? '保存课程' : '新建课程' }}
              </el-button>
            </el-card>

            <el-card class="panel list-panel">
              <template #header>
                <div class="card-header">
                  <span>课程列表</span>
                  <el-button text type="primary" @click="resetCourseForm">新建</el-button>
                </div>
              </template>
              <el-empty v-if="!courses.length" description="暂无课程" />
              <div v-else class="compact-list">
                <div v-for="item in courses" :key="item.id" class="compact-row" :class="{ active: selectedCourseId === item.id }">
                  <button @click="selectCourse(item)">
                    <strong>{{ item.title }}</strong>
                    <span>{{ item.subject }} · {{ formatTime(item.updated_at) }}</span>
                  </button>
                  <el-button text type="danger" @click="removeCourse(item)">删除</el-button>
                </div>
              </div>
            </el-card>
          </el-col>

          <el-col :span="8">
            <el-card class="panel">
              <template #header><span>章节管理</span></template>
              <el-form :model="chapterForm" label-position="top">
                <el-form-item label="所属课程">
                  <el-select v-model="chapterForm.course_id" placeholder="选择课程">
                    <el-option v-for="item in courses" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="章节名称">
                  <el-input v-model="chapterForm.title" placeholder="例如：第 1 章 Python 基础" />
                </el-form-item>
                <el-form-item label="排序">
                  <el-input-number v-model="chapterForm.sort_order" :min="0" />
                </el-form-item>
                <el-form-item label="说明">
                  <el-input v-model="chapterForm.description" type="textarea" :rows="3" />
                </el-form-item>
              </el-form>
              <el-button type="primary" class="wide-btn" :disabled="!chapterForm.course_id" @click="saveChapter">
                {{ chapterForm.id ? '保存章节' : '新建章节' }}
              </el-button>
            </el-card>

            <el-card class="panel list-panel">
              <template #header>
                <div class="card-header">
                  <span>章节列表</span>
                  <el-button text type="primary" @click="resetChapterForm">新建</el-button>
                </div>
              </template>
              <el-empty v-if="!chapters.length" description="暂无章节" />
              <div v-else class="compact-list">
                <div v-for="item in chapters" :key="item.id" class="compact-row" :class="{ active: selectedChapterId === item.id }">
                  <button @click="selectChapter(item)">
                    <strong>{{ item.title }}</strong>
                    <span>排序 {{ item.sort_order }}</span>
                  </button>
                  <el-button text type="danger" @click="removeChapter(item)">删除</el-button>
                </div>
              </div>
            </el-card>
          </el-col>

          <el-col :span="8">
            <el-card class="panel">
              <template #header><span>知识点管理</span></template>
              <el-form :model="pointForm" label-position="top">
                <el-form-item label="所属课程">
                  <el-select v-model="pointForm.course_id" placeholder="选择课程" @change="loadChapters">
                    <el-option v-for="item in courses" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="所属章节">
                  <el-select v-model="pointForm.chapter_id" clearable placeholder="可选">
                    <el-option v-for="item in chapters" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="知识点">
                  <el-input v-model="pointForm.title" placeholder="例如：列表推导式" />
                </el-form-item>
                <el-form-item label="标签">
                  <el-input v-model="pointTagsText" placeholder="用逗号分隔，例如：基础,循环,列表" />
                </el-form-item>
                <el-form-item label="说明">
                  <el-input v-model="pointForm.description" type="textarea" :rows="3" />
                </el-form-item>
              </el-form>
              <el-button type="primary" class="wide-btn" :disabled="!pointForm.course_id" @click="savePoint">
                {{ pointForm.id ? '保存知识点' : '新建知识点' }}
              </el-button>
            </el-card>

            <el-card class="panel list-panel">
              <template #header>
                <div class="card-header">
                  <span>知识点列表</span>
                  <el-button text type="primary" @click="resetPointForm">新建</el-button>
                </div>
              </template>
              <el-empty v-if="!points.length" description="暂无知识点" />
              <div v-else class="compact-list">
                <div v-for="item in points" :key="item.id" class="compact-row" :class="{ active: selectedPointId === item.id }">
                  <button @click="selectPoint(item)">
                    <strong>{{ item.title }}</strong>
                    <span>{{ item.chapter_title || '未关联章节' }}</span>
                  </button>
                  <el-button text type="danger" @click="removePoint(item)">删除</el-button>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>

      <el-tab-pane label="知识库" name="documents">
        <el-row :gutter="18">
          <el-col :span="9">
            <el-card class="panel">
              <template #header><span>上传/录入知识文档</span></template>
              <el-form :model="documentForm" label-position="top">
                <el-form-item label="标题">
                  <el-input v-model="documentForm.title" placeholder="文档标题" />
                </el-form-item>
                <el-form-item label="科目">
                  <el-input v-model="documentForm.subject" placeholder="Python" />
                </el-form-item>
                <el-form-item label="关联课程">
                  <el-select v-model="documentForm.course_id" clearable placeholder="选择课程" @change="loadChapters">
                    <el-option v-for="item in courses" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="关联章节">
                  <el-select v-model="documentForm.chapter_id" clearable placeholder="可选">
                    <el-option v-for="item in chapters" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="关联知识点">
                  <el-select v-model="documentForm.knowledge_point_id" clearable placeholder="可选">
                    <el-option v-for="item in points" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="摘要">
                  <el-input v-model="documentForm.summary" type="textarea" :rows="2" />
                </el-form-item>
                <el-form-item label="正文">
                  <el-input v-model="documentForm.content" type="textarea" :rows="8" />
                </el-form-item>
              </el-form>
              <el-upload :auto-upload="false" :show-file-list="false" accept=".pdf,.docx,.doc,.md,.txt" :on-change="uploadDoc" drag>
                <div class="upload-text">拖拽或点击上传资料</div>
                <div class="upload-hint">支持 PDF / Word / Markdown / txt</div>
              </el-upload>
              <el-button type="primary" class="wide-btn doc-save-btn" @click="saveDocument">
                {{ documentForm.id ? '保存文档' : '保存到知识库' }}
              </el-button>
            </el-card>
          </el-col>
          <el-col :span="15">
            <el-card class="panel">
              <template #header>
                <div class="card-header">
                  <span>知识文档</span>
                  <div class="filter-line">
                    <el-input v-model="documentFilters.keyword" clearable placeholder="搜索文档" @keyup.enter="loadDocuments" />
                    <el-button type="primary" @click="loadDocuments">查询</el-button>
                  </div>
                </div>
              </template>
              <el-empty v-if="!documents.length" description="暂无知识文档" />
              <div v-else class="document-list">
                <div v-for="item in documents" :key="item.id" class="document-row">
                  <button @click="openDocument(item)">
                    <strong>{{ item.title }}</strong>
                    <span>{{ item.subject }} · {{ item.knowledge_point_title || item.chapter_title || item.course_title || '未关联' }} · {{ formatTime(item.updated_at) }}</span>
                    <p>{{ item.summary || '暂无摘要' }}</p>
                  </button>
                  <el-button text type="danger" @click="removeDocument(item)">删除</el-button>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>

      <el-tab-pane label="关联与生成" name="links">
        <el-card class="panel">
          <template #header><span>知识点资源关联</span></template>
          <div class="link-controls">
            <el-select v-model="selectedPointId" filterable placeholder="选择知识点" @change="loadLinked">
              <el-option v-for="item in points" :key="item.id" :label="item.title" :value="item.id" />
            </el-select>
            <el-select v-model="selectedQuestionSetId" filterable clearable placeholder="选择题集">
              <el-option v-for="item in questionSets" :key="item.id" :label="item.title" :value="item.id" />
            </el-select>
            <el-button :disabled="!selectedPointId || !selectedQuestionSetId" @click="linkQuestionSet">关联题集</el-button>
            <el-select v-model="selectedCoursePlanId" filterable clearable placeholder="选择课程方案">
              <el-option v-for="item in coursePlans" :key="item.id" :label="item.title" :value="item.id" />
            </el-select>
            <el-button :disabled="!selectedPointId || !selectedCoursePlanId" @click="linkCoursePlan">关联方案</el-button>
          </div>
        </el-card>

        <el-row :gutter="18" class="link-grid">
          <el-col :span="12">
            <el-card class="panel">
              <template #header><span>从知识库生成题目</span></template>
              <el-form :model="generateForm" label-width="88px">
                <el-form-item label="知识点">
                  <el-select v-model="generateForm.knowledge_point_id" filterable placeholder="选择知识点">
                    <el-option v-for="item in points" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="数量">
                  <el-input-number v-model="generateForm.count" :min="1" :max="10" />
                </el-form-item>
                <el-form-item label="难度">
                  <el-select v-model="generateForm.difficulty">
                    <el-option label="简单" value="easy" />
                    <el-option label="中等" value="medium" />
                    <el-option label="困难" value="hard" />
                  </el-select>
                </el-form-item>
              </el-form>
              <el-button type="primary" :loading="generatingQuestions" @click="generateQuestions">生成并保存到题库</el-button>
            </el-card>
          </el-col>
          <el-col :span="12">
            <el-card class="panel">
              <template #header><span>从知识库生成教案</span></template>
              <el-form :model="generateForm" label-width="88px">
                <el-form-item label="受众">
                  <el-input v-model="generateForm.target_audience" placeholder="例如：零基础学生" />
                </el-form-item>
                <el-form-item label="课时">
                  <el-input v-model="generateForm.duration" placeholder="例如：45 分钟" />
                </el-form-item>
                <el-form-item label="目标">
                  <el-input v-model="generateForm.objectives" type="textarea" :rows="2" />
                </el-form-item>
              </el-form>
              <el-button type="primary" :loading="generatingPlan" @click="generatePlan">生成并保存到课程方案</el-button>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getCourseHistory, updateCourseDetail } from '@/api/course'
import { getQuestionHistory, updateQuestionSet } from '@/api/question'
import {
  createKnowledgeDocument,
  createKnowledgePoint,
  createResourceChapter,
  createResourceCourse,
  deleteKnowledgeDocument,
  deleteKnowledgePoint,
  deleteResourceChapter,
  deleteResourceCourse,
  generateCoursePlanFromKnowledge,
  generateQuestionsFromKnowledge,
  getKnowledgeDocument,
  getKnowledgeDocuments,
  getKnowledgePoints,
  getResourceChapters,
  getResourceCourses,
  updateKnowledgeDocument,
  updateKnowledgePoint,
  updateResourceChapter,
  updateResourceCourse,
  uploadKnowledgeDocument,
} from '@/api/resources'

const activeTab = ref('structure')
const courses = ref([])
const chapters = ref([])
const points = ref([])
const documents = ref([])
const questionSets = ref([])
const coursePlans = ref([])
const selectedCourseId = ref('')
const selectedChapterId = ref('')
const selectedPointId = ref('')
const selectedQuestionSetId = ref('')
const selectedCoursePlanId = ref('')
const pointTagsText = ref('')
const generatingQuestions = ref(false)
const generatingPlan = ref(false)

const courseForm = reactive({ id: '', title: '', subject: 'Python', description: '', favorite: false })
const chapterForm = reactive({ id: '', course_id: '', title: '', description: '', sort_order: 0 })
const pointForm = reactive({ id: '', course_id: '', chapter_id: '', title: '', description: '', tags: [], sort_order: 0 })
const documentForm = reactive({ id: '', title: '', subject: 'Python', course_id: '', chapter_id: '', knowledge_point_id: '', filename: '', summary: '', content: '', favorite: false })
const documentFilters = reactive({ keyword: '' })
const generateForm = reactive({ knowledge_point_id: '', subject: 'Python', count: 5, difficulty: 'medium', question_type: 'choice', target_audience: '', duration: '', objectives: '' })

async function loadAll() {
  await loadCourses()
  await loadChapters()
  await loadPoints()
  await loadDocuments()
  await loadLinked()
}

async function loadCourses() {
  courses.value = (await getResourceCourses()).items || []
}

async function loadChapters() {
  chapters.value = (await getResourceChapters({ course_id: selectedCourseId.value || pointForm.course_id || documentForm.course_id || undefined })).items || []
}

async function loadPoints() {
  points.value = (await getKnowledgePoints({ course_id: selectedCourseId.value || undefined, chapter_id: selectedChapterId.value || undefined })).items || []
}

async function loadDocuments() {
  documents.value = (await getKnowledgeDocuments({ keyword: documentFilters.keyword || undefined })).items || []
}

async function loadLinked() {
  const [questions, plans] = await Promise.all([getQuestionHistory(), getCourseHistory()])
  questionSets.value = questions.items || []
  coursePlans.value = plans.items || []
}

async function saveCourse() {
  if (!courseForm.title.trim()) return ElMessage.warning('请填写课程名称')
  if (courseForm.id) {
    await updateResourceCourse(courseForm.id, { ...courseForm })
  } else {
    await createResourceCourse({ ...courseForm })
  }
  resetCourseForm()
  await loadCourses()
  ElMessage.success('课程已保存')
}

function selectCourse(item) {
  Object.assign(courseForm, item)
  selectedCourseId.value = item.id
  chapterForm.course_id = item.id
  pointForm.course_id = item.id
  documentForm.course_id = item.id
  loadChapters().then(loadPoints)
}

function resetCourseForm() {
  Object.assign(courseForm, { id: '', title: '', subject: 'Python', description: '', favorite: false })
}

async function removeCourse(item) {
  await ElMessageBox.confirm(`确定删除课程「${item.title}」及其章节、知识点吗？`, '删除课程', { type: 'warning' })
  await deleteResourceCourse(item.id)
  await loadAll()
  ElMessage.success('课程已删除')
}

async function saveChapter() {
  if (!chapterForm.course_id || !chapterForm.title.trim()) return ElMessage.warning('请选择课程并填写章节名称')
  if (chapterForm.id) {
    await updateResourceChapter(chapterForm.id, { ...chapterForm })
  } else {
    await createResourceChapter({ ...chapterForm })
  }
  resetChapterForm()
  await loadChapters()
  ElMessage.success('章节已保存')
}

function selectChapter(item) {
  Object.assign(chapterForm, item)
  selectedChapterId.value = item.id
  pointForm.chapter_id = item.id
  documentForm.chapter_id = item.id
  loadPoints()
}

function resetChapterForm() {
  Object.assign(chapterForm, { id: '', course_id: selectedCourseId.value || '', title: '', description: '', sort_order: 0 })
}

async function removeChapter(item) {
  await ElMessageBox.confirm(`确定删除章节「${item.title}」吗？`, '删除章节', { type: 'warning' })
  await deleteResourceChapter(item.id)
  await loadChapters()
  await loadPoints()
  ElMessage.success('章节已删除')
}

async function savePoint() {
  if (!pointForm.course_id || !pointForm.title.trim()) return ElMessage.warning('请选择课程并填写知识点')
  const payload = { ...pointForm, tags: splitTags(pointTagsText.value) }
  if (pointForm.id) {
    await updateKnowledgePoint(pointForm.id, payload)
  } else {
    await createKnowledgePoint(payload)
  }
  resetPointForm()
  await loadPoints()
  ElMessage.success('知识点已保存')
}

function selectPoint(item) {
  Object.assign(pointForm, item)
  selectedPointId.value = item.id
  generateForm.knowledge_point_id = item.id
  documentForm.knowledge_point_id = item.id
  pointTagsText.value = (item.tags || []).join(',')
}

function resetPointForm() {
  Object.assign(pointForm, { id: '', course_id: selectedCourseId.value || '', chapter_id: selectedChapterId.value || '', title: '', description: '', tags: [], sort_order: 0 })
  pointTagsText.value = ''
}

async function removePoint(item) {
  await ElMessageBox.confirm(`确定删除知识点「${item.title}」吗？`, '删除知识点', { type: 'warning' })
  await deleteKnowledgePoint(item.id)
  await loadPoints()
  ElMessage.success('知识点已删除')
}

async function uploadDoc(file) {
  const rawFile = file.raw
  const saved = await uploadKnowledgeDocument(rawFile, {
    subject: documentForm.subject,
    course_id: documentForm.course_id || undefined,
    chapter_id: documentForm.chapter_id || undefined,
    knowledge_point_id: documentForm.knowledge_point_id || undefined,
  })
  Object.assign(documentForm, saved)
  await loadDocuments()
  ElMessage.success('文档已上传并保存')
}

async function saveDocument() {
  if (!documentForm.title.trim()) return ElMessage.warning('请填写文档标题')
  if (documentForm.id) {
    await updateKnowledgeDocument(documentForm.id, { ...documentForm })
  } else {
    await createKnowledgeDocument({ ...documentForm })
  }
  resetDocumentForm()
  await loadDocuments()
  ElMessage.success('文档已保存')
}

async function openDocument(item) {
  Object.assign(documentForm, await getKnowledgeDocument(item.id))
}

function resetDocumentForm() {
  Object.assign(documentForm, { id: '', title: '', subject: 'Python', course_id: selectedCourseId.value || '', chapter_id: selectedChapterId.value || '', knowledge_point_id: selectedPointId.value || '', filename: '', summary: '', content: '', favorite: false })
}

async function removeDocument(item) {
  await ElMessageBox.confirm(`确定删除文档「${item.title}」吗？`, '删除文档', { type: 'warning' })
  await deleteKnowledgeDocument(item.id)
  await loadDocuments()
  ElMessage.success('文档已删除')
}

async function linkQuestionSet() {
  await updateQuestionSet(selectedQuestionSetId.value, { knowledge_point_id: selectedPointId.value })
  await loadLinked()
  ElMessage.success('题集已关联知识点')
}

async function linkCoursePlan() {
  await updateCourseDetail(selectedCoursePlanId.value, { knowledge_point_id: selectedPointId.value })
  await loadLinked()
  ElMessage.success('课程方案已关联知识点')
}

async function generateQuestions() {
  if (!generateForm.knowledge_point_id) return ElMessage.warning('请先选择知识点')
  generatingQuestions.value = true
  try {
    await generateQuestionsFromKnowledge({ ...generateForm })
    await loadLinked()
    ElMessage.success('题目已生成并保存到题库')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '生成失败')
  } finally {
    generatingQuestions.value = false
  }
}

async function generatePlan() {
  if (!generateForm.knowledge_point_id) return ElMessage.warning('请先选择知识点')
  generatingPlan.value = true
  try {
    await generateCoursePlanFromKnowledge({ ...generateForm })
    await loadLinked()
    ElMessage.success('教案已生成并保存到课程方案')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '生成失败')
  } finally {
    generatingPlan.value = false
  }
}

function splitTags(value) {
  return String(value || '').split(/[,，]/).map((item) => item.trim()).filter(Boolean)
}

function formatTime(value) {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : ''
}

onMounted(loadAll)
</script>

<style scoped>
.resources-view {
  padding-bottom: 20px;
}
.panel {
  border-radius: 12px;
}
.list-panel {
  margin-top: 16px;
}
.card-header,
.compact-row,
.document-row,
.link-controls,
.filter-line,
.uploaded-file {
  display: flex;
  align-items: center;
  gap: 10px;
}
.card-header,
.compact-row,
.document-row {
  justify-content: space-between;
}
.wide-btn {
  width: 100%;
}
.doc-save-btn {
  margin-top: 12px;
}
.compact-list,
.document-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.compact-row,
.document-row {
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}
.compact-row.active {
  border-color: var(--primary);
  background: #eef2ff;
}
.compact-row button,
.document-row button {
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
.compact-row span,
.document-row strong,
.document-row span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.compact-row span,
.document-row span {
  color: var(--text-muted);
  font-size: 12px;
}
.document-row p {
  margin: 4px 0 0;
  color: var(--text-secondary);
  font-size: 13px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.upload-text {
  color: var(--text-secondary);
}
.upload-hint {
  color: var(--text-muted);
  font-size: 12px;
}
.filter-line {
  width: 360px;
}
.link-controls {
  flex-wrap: wrap;
}
.link-controls .el-select {
  width: 220px;
}
.link-grid {
  margin-top: 18px;
}
:deep(.el-select) {
  width: 100%;
}
@media (max-width: 1000px) {
  .compact-row,
  .document-row,
  .filter-line,
  .link-controls {
    align-items: stretch;
    flex-direction: column;
  }
  .filter-line,
  .link-controls .el-select {
    width: 100%;
  }
}
</style>
