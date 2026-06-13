<template>
  <div class="user-management">
    <section class="page-header">
      <div>
        <h1>用户管理</h1>
        <p>仅超级管理员可创建、编辑和停用教师账号。</p>
      </div>
      <div class="header-actions">
        <el-button :icon="Refresh" :loading="loading" @click="loadUsers">刷新</el-button>
        <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增用户</el-button>
      </div>
    </section>

    <el-card class="toolbar-card">
      <div class="toolbar">
        <el-select v-model="filters.role" clearable placeholder="按角色筛选" @change="loadUsers">
          <el-option label="管理员" value="admin" />
          <el-option label="教师" value="teacher" />
        </el-select>
        <el-select v-model="filters.active" clearable placeholder="按状态筛选" @change="loadUsers">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
        </el-select>
      </div>
    </el-card>

    <el-card>
      <el-table :data="users" v-loading="loading" border stripe>
        <el-table-column prop="username" label="用户名" min-width="160" />
        <el-table-column prop="full_name" label="姓名" min-width="140" />
        <el-table-column prop="role" label="角色" width="110">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'info'">
              {{ row.role === 'admin' ? '管理员' : '教师' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.active ? 'success' : 'warning'">
              {{ row.active ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" min-width="180" />
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" :icon="EditPen" @click="openEditDialog(row)">编辑</el-button>
            <el-button
              text
              :type="row.active ? 'warning' : 'success'"
              @click="toggleActive(row)"
            >
              {{ row.active ? '停用' : '启用' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogMode === 'create' ? '新增用户' : '编辑用户'" width="560px">
      <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="dialogMode === 'edit'" />
        </el-form-item>
        <el-form-item label="姓名" prop="full_name">
          <el-input v-model="form.full_name" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role">
            <el-option label="管理员" value="admin" />
            <el-option label="教师" value="teacher" />
          </el-select>
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            :placeholder="dialogMode === 'create' ? '请输入密码' : '留空则不修改密码'"
            show-password
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { EditPen, Plus, Refresh } from '@element-plus/icons-vue'
import { createUser, deactivateUser, getUsers, updateUser } from '@/api/admin'

const loading = ref(false)
const saving = ref(false)
const users = ref([])
const dialogVisible = ref(false)
const dialogMode = ref('create')
const formRef = ref()

const filters = reactive({
  role: '',
  active: '',
})

const form = reactive({
  id: '',
  username: '',
  full_name: '',
  role: 'teacher',
  password: '',
  active: true,
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [
    {
      validator: (_rule, value, callback) => {
        if (dialogMode.value === 'create' && !value) return callback(new Error('请输入密码'))
        callback()
      },
      trigger: 'blur',
    },
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
}

async function loadUsers() {
  loading.value = true
  try {
    const params = {}
    if (filters.role) params.role = filters.role
    if (filters.active !== '') params.active = filters.active
    const res = await getUsers(params)
    users.value = res.items || []
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '用户列表加载失败')
  } finally {
    loading.value = false
  }
}

function openCreateDialog() {
  dialogMode.value = 'create'
  Object.assign(form, {
    id: '',
    username: '',
    full_name: '',
    role: 'teacher',
    password: '',
    active: true,
  })
  dialogVisible.value = true
}

function openEditDialog(row) {
  dialogMode.value = 'edit'
  Object.assign(form, {
    id: row.id,
    username: row.username,
    full_name: row.full_name || '',
    role: row.role || 'teacher',
    password: '',
    active: !!row.active,
  })
  dialogVisible.value = true
}

async function submitForm() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    if (dialogMode.value === 'create') {
      await createUser({
        username: form.username,
        password: form.password,
        role: form.role,
        full_name: form.full_name,
        active: form.active,
      })
      ElMessage.success('用户已创建')
    } else {
      const payload = {
        username: form.username,
        role: form.role,
        full_name: form.full_name,
        active: form.active,
      }
      if (form.password) payload.password = form.password
      await updateUser(form.id, payload)
      ElMessage.success('用户已更新')
    }
    dialogVisible.value = false
    await loadUsers()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function toggleActive(row) {
  const action = row.active ? '停用' : '启用'
  try {
    await ElMessageBox.confirm(`确认${action}用户 ${row.username} 吗？`, '提示', {
      type: 'warning',
      confirmButtonText: '确认',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }

  try {
    if (row.active) {
      await deactivateUser(row.id)
    } else {
      await updateUser(row.id, { active: true })
    }
    ElMessage.success(`已${action}`)
    await loadUsers()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || err.message || `${action}失败`)
  }
}

onMounted(loadUsers)
</script>

<style scoped>
.user-management {
  max-width: 1200px;
  margin: 0 auto;
}
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.page-header h1 {
  font-size: 24px;
  margin-bottom: 6px;
}
.page-header p {
  color: var(--text-secondary);
  font-size: 13px;
}
.header-actions {
  display: flex;
  gap: 10px;
}
.toolbar-card {
  margin-bottom: 16px;
}
.toolbar {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.toolbar :deep(.el-select) {
  width: 180px;
}
.el-select {
  width: 100%;
}
</style>
