<template>
  <div class="classrooms-view">
    <section class="workspace">
      <div class="left-panel">
        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span>班级管理</span>
              <el-button size="small" @click="resetClassForm">新建</el-button>
            </div>
          </template>
          <el-form label-position="top" :model="classForm">
            <el-form-item label="班级名称">
              <el-input v-model="classForm.name" placeholder="如：高一 1 班" />
            </el-form-item>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="学科">
                  <el-input v-model="classForm.subject" placeholder="数学" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="年级">
                  <el-input v-model="classForm.grade" placeholder="高一" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="说明">
              <el-input v-model="classForm.description" type="textarea" :rows="3" placeholder="班级说明" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="savingClass" @click="saveClass">
                {{ editingClassId ? '保存班级' : '创建班级' }}
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span>班级列表</span>
              <el-button size="small" @click="loadClasses">刷新</el-button>
            </div>
          </template>
          <el-input v-model="classKeyword" clearable placeholder="搜索班级" @keyup.enter="loadClasses" />
          <div class="class-list">
            <button
              v-for="item in classes"
              :key="item.id"
              class="class-item"
              :class="{ active: selectedClass?.id === item.id }"
              @click="selectClass(item)"
            >
              <strong>{{ item.name }}</strong>
              <span>{{ item.grade || '未填年级' }} · {{ item.subject || '未填学科' }}</span>
              <small>{{ item.student_count }} 名学生 · {{ item.assignment_count }} 份作业</small>
            </button>
            <el-empty v-if="!classes.length" description="暂无班级" />
          </div>
        </el-card>
      </div>

      <div class="main-panel">
        <el-card shadow="never">
          <template #header>
            <div class="panel-header">
              <span>{{ selectedClass ? selectedClass.name : '选择班级后管理学生' }}</span>
              <el-tag v-if="selectedClass" type="success">{{ selectedClass.invite_code }}</el-tag>
            </div>
          </template>
          <el-alert
            v-if="!selectedClass"
            title="先创建或选择一个班级，再添加学生账号、发布作业。"
            type="info"
            :closable="false"
          />
          <template v-else>
            <el-tabs v-model="activeTab">
              <el-tab-pane label="学生账号" name="students">
                <el-form class="inline-form" :model="studentForm">
                  <el-input v-model="studentForm.student_name" placeholder="学生姓名" />
                  <el-input v-model="studentForm.student_identifier" placeholder="学号" />
                  <el-input v-model="studentForm.username" placeholder="登录账号" />
                  <el-input v-model="studentForm.password" placeholder="初始密码" />
                  <el-button type="primary" :loading="savingStudent" @click="saveStudent">添加学生</el-button>
                </el-form>
                <el-table :data="students" border stripe>
                  <el-table-column prop="student_name" label="姓名" min-width="120" />
                  <el-table-column prop="student_identifier" label="学号" min-width="100" />
                  <el-table-column prop="username" label="账号" min-width="130" />
                  <el-table-column label="状态" width="90">
                    <template #default="{ row }">
                      <el-tag :type="row.active ? 'success' : 'info'">{{ row.active ? '启用' : '停用' }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column label="操作" width="210" fixed="right">
                    <template #default="{ row }">
                      <el-button size="small" @click="resetPassword(row)">重置密码</el-button>
                      <el-button size="small" :type="row.active ? 'warning' : 'success'" @click="toggleStudent(row)">
                        {{ row.active ? '停用' : '启用' }}
                      </el-button>
                    </template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>

              <el-tab-pane label="发布作业" name="assignments">
                <div class="publish-bar">
                  <el-select v-model="publishAssignmentId" filterable placeholder="选择第三阶段创建的作业">
                    <el-option v-for="item in assignments" :key="item.id" :label="item.title" :value="item.id" />
                  </el-select>
                  <el-button type="primary" :disabled="!publishAssignmentId" @click="publishAssignment">发布到班级</el-button>
                </div>
                <el-table :data="classAssignments" border stripe>
                  <el-table-column prop="title" label="作业" min-width="180" />
                  <el-table-column prop="subject" label="科目" width="110" />
                  <el-table-column prop="submission_count" label="已提交" width="90" />
                  <el-table-column prop="graded_count" label="已批改" width="90" />
                  <el-table-column prop="average_score" label="平均分" width="90" />
                </el-table>
              </el-tab-pane>

              <el-tab-pane label="统计概览" name="dashboard">
                <div class="stats-grid">
                  <div class="metric">
                    <span>学生数</span>
                    <strong>{{ students.length }}</strong>
                  </div>
                  <div class="metric">
                    <span>已发布作业</span>
                    <strong>{{ classAssignments.length }}</strong>
                  </div>
                  <div class="metric">
                    <span>待批改提交</span>
                    <strong>{{ pendingCount }}</strong>
                  </div>
                </div>
                <el-table :data="dashboard.statistics || []" border stripe>
                  <el-table-column prop="title" label="作业" min-width="180" />
                  <el-table-column prop="total" label="提交数" width="90" />
                  <el-table-column prop="graded" label="已批改" width="90" />
                  <el-table-column prop="average_score" label="平均分" width="90" />
                  <el-table-column prop="pass_rate" label="通过率" width="100">
                    <template #default="{ row }">{{ formatRate(row.pass_rate) }}</template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>
            </el-tabs>
          </template>
        </el-card>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createClass,
  createClassStudent,
  getClassAssignments,
  getClassDashboard,
  getClasses,
  getClassStudents,
  publishAssignmentToClass,
  updateClassStudent,
} from '@/api/collaboration'
import { getAssignments } from '@/api/assignments'

const classes = ref([])
const selectedClass = ref(null)
const students = ref([])
const assignments = ref([])
const classAssignments = ref([])
const dashboard = ref({})
const classKeyword = ref('')
const activeTab = ref('students')
const publishAssignmentId = ref('')
const savingClass = ref(false)
const savingStudent = ref(false)
const editingClassId = ref('')

const classForm = reactive({ name: '', subject: '', grade: '', description: '' })
const studentForm = reactive({ student_name: '', student_identifier: '', username: '', password: 'student123' })

const pendingCount = computed(() =>
  (dashboard.value.statistics || []).reduce((sum, item) => sum + (item.pending || 0), 0)
)

function resetClassForm() {
  editingClassId.value = ''
  Object.assign(classForm, { name: '', subject: '', grade: '', description: '' })
}

async function loadClasses() {
  const res = await getClasses({ keyword: classKeyword.value })
  classes.value = res.items || []
  if (!selectedClass.value && classes.value.length) {
    await selectClass(classes.value[0])
  }
}

async function saveClass() {
  if (!classForm.name.trim()) {
    ElMessage.warning('请填写班级名称')
    return
  }
  savingClass.value = true
  try {
    await createClass({ ...classForm })
    ElMessage.success('班级已创建')
    resetClassForm()
    await loadClasses()
  } finally {
    savingClass.value = false
  }
}

async function selectClass(item) {
  selectedClass.value = item
  await Promise.all([loadStudents(), loadClassAssignments(), loadDashboard(), loadAssignments()])
}

async function loadStudents() {
  if (!selectedClass.value) return
  const res = await getClassStudents(selectedClass.value.id)
  students.value = res.items || []
}

async function loadAssignments() {
  const res = await getAssignments({ status: 'published' })
  const all = await getAssignments()
  assignments.value = [...(res.items || []), ...(all.items || []).filter(item => item.status !== 'published')]
}

async function loadClassAssignments() {
  if (!selectedClass.value) return
  const res = await getClassAssignments(selectedClass.value.id)
  classAssignments.value = res.items || []
}

async function loadDashboard() {
  if (!selectedClass.value) return
  dashboard.value = await getClassDashboard(selectedClass.value.id)
}

async function saveStudent() {
  if (!studentForm.student_name.trim() || !studentForm.username.trim()) {
    ElMessage.warning('请填写学生姓名和登录账号')
    return
  }
  savingStudent.value = true
  try {
    await createClassStudent(selectedClass.value.id, { ...studentForm })
    ElMessage.success('学生账号已创建')
    Object.assign(studentForm, { student_name: '', student_identifier: '', username: '', password: 'student123' })
    await loadStudents()
  } finally {
    savingStudent.value = false
  }
}

async function resetPassword(row) {
  const password = await ElMessageBox.prompt('输入新密码', '重置学生密码', {
    inputValue: 'student123',
    inputPattern: /^.{6,64}$/,
    inputErrorMessage: '密码长度需为 6-64 位',
  })
  await updateClassStudent(row.id, { password: password.value })
  ElMessage.success('密码已重置')
}

async function toggleStudent(row) {
  await updateClassStudent(row.id, { active: !row.active })
  ElMessage.success(row.active ? '学生已停用' : '学生已启用')
  await loadStudents()
}

async function publishAssignment() {
  await publishAssignmentToClass(selectedClass.value.id, publishAssignmentId.value)
  ElMessage.success('作业已发布到班级')
  publishAssignmentId.value = ''
  await Promise.all([loadClassAssignments(), loadDashboard(), loadClasses()])
}

function formatRate(value) {
  if (value === null || value === undefined) return '-'
  return `${Math.round(value * 100)}%`
}

onMounted(loadClasses)
</script>

<style scoped>
.classrooms-view {
  min-height: 100%;
}

.workspace {
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

.left-panel,
.main-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 700;
}

.class-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 12px;
}

.class-item {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: #fff;
  text-align: left;
  cursor: pointer;
}

.class-item.active {
  border-color: var(--primary);
  background: #eef2ff;
}

.class-item span,
.class-item small {
  color: var(--text-secondary);
}

.inline-form {
  display: grid;
  grid-template-columns: repeat(4, minmax(120px, 1fr)) 110px;
  gap: 10px;
  margin-bottom: 14px;
}

.publish-bar {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) 130px;
  gap: 10px;
  margin-bottom: 14px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 14px;
}

.metric {
  padding: 14px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: #f8fafc;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.metric span {
  color: var(--text-secondary);
  font-size: 13px;
}

.metric strong {
  color: var(--text-primary);
  font-size: 26px;
}

@media (max-width: 1100px) {
  .workspace {
    grid-template-columns: 1fr;
  }

  .inline-form {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
