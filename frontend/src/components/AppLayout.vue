<template>
  <el-container class="app-layout">
    <el-aside width="240px" class="sidebar">
      <div class="logo" @click="router.push('/')">
        <div class="logo-mark">
          <div class="logo-icon">
            <el-icon size="24"><School /></el-icon>
          </div>
        </div>
        <div class="logo-text">
          <span class="logo-title">教学助手</span>
          <span class="logo-subtitle">AI Teaching Copilot</span>
        </div>
      </div>
      <el-menu :default-active="$route.path" router class="sidebar-menu">
        <el-menu-item index="/">
          <el-icon><HomeFilled /></el-icon>
          <span>首页</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/chat">
          <el-icon><ChatDotRound /></el-icon>
          <span>智能对话</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/question">
          <el-icon><Document /></el-icon>
          <span>智能出题</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/resources">
          <el-icon><Collection /></el-icon>
          <span>资源库</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/homework">
          <el-icon><EditPen /></el-icon>
          <span>作业批改</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/assignments">
          <el-icon><Tickets /></el-icon>
          <span>教学闭环</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/classrooms">
          <el-icon><UserFilled /></el-icon>
          <span>班级协同</span>
        </el-menu-item>
        <el-menu-item v-if="isStudent" index="/student-space">
          <el-icon><Reading /></el-icon>
          <span>学习空间</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/course">
          <el-icon><Reading /></el-icon>
          <span>课程设计</span>
        </el-menu-item>
        <el-menu-item v-if="!isStudent" index="/review">
          <el-icon><WarningFilled /></el-icon>
          <span>审核中心</span>
        </el-menu-item>
        <el-menu-item v-if="isAdmin" index="/admin/users">
          <el-icon><UserFilled /></el-icon>
          <span>用户管理</span>
        </el-menu-item>
      </el-menu>
      <div class="sidebar-footer">
        <div class="version-badge">v1.0</div>
      </div>
    </el-aside>
    <el-container>
      <el-header class="header">
        <div class="header-title">
          <h2>{{ pageTitle }}</h2>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <div class="user-avatar-wrap">
              <el-avatar :size="34" class="user-avatar">
                {{ (userStore.userInfo.username || 'U').charAt(0).toUpperCase() }}
              </el-avatar>
              <span class="user-name">{{ userStore.userInfo.username || '用户' }}</span>
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import {
  HomeFilled,
  ChatDotRound,
  Document,
  Collection,
  EditPen,
  Tickets,
  Reading,
  School,
  ArrowDown,
  WarningFilled,
  UserFilled,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const isAdmin = computed(() => userStore.userInfo?.role === 'admin')
const isStudent = computed(() => userStore.userInfo?.role === 'student')

const pageTitle = computed(() => {
  const titles = {
    '/': '首页',
    '/chat': '智能对话',
    '/question': '智能出题',
    '/resources': '资源库',
    '/homework': '作业批改',
    '/assignments': '教学闭环',
    '/classrooms': '班级协同',
    '/student-space': '学习空间',
    '/course': '课程设计',
    '/review': '审核中心',
    '/admin/users': '用户管理',
  }
  return titles[route.path] || '教学助手'
})

function handleCommand(cmd) {
  if (cmd === 'logout') {
    userStore.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.app-layout {
  height: 100vh;
}

.sidebar {
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
}
.sidebar::after {
  content: '';
  position: absolute;
  top: 0;
  right: 0;
  width: 1px;
  height: 100%;
  background: linear-gradient(180deg, rgba(129, 140, 248, 0.3) 0%, rgba(6, 182, 212, 0.1) 100%);
}

.logo {
  min-height: 88px;
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 12px;
  margin: 14px 12px 10px;
  padding: 14px;
  color: #fff;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  border-radius: 14px;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.13), rgba(255, 255, 255, 0.05)),
    linear-gradient(135deg, rgba(30, 64, 175, 0.44), rgba(15, 23, 42, 0.1));
  border: 1px solid rgba(191, 219, 254, 0.18);
  box-shadow: 0 12px 28px rgba(6, 12, 40, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.16);
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}
.logo:hover {
  transform: translateY(-1px);
  border-color: rgba(191, 219, 254, 0.38);
  box-shadow: 0 16px 36px rgba(6, 12, 40, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.18);
}
.logo-mark {
  width: 48px;
  height: 48px;
  position: relative;
  flex-shrink: 0;
}
.logo-mark::after {
  content: '';
  position: absolute;
  left: 7px;
  right: 7px;
  bottom: -4px;
  height: 2px;
  border-radius: 999px;
  background: linear-gradient(90deg, transparent, rgba(191, 219, 254, 0.82), transparent);
}
.logo-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0)),
    linear-gradient(135deg, #1d4ed8 0%, #1e40af 56%, #172554 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  z-index: 1;
  box-shadow: 0 10px 18px rgba(15, 23, 42, 0.26);
  border: 1px solid rgba(255, 255, 255, 0.16);
}
.logo-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
  position: relative;
  z-index: 1;
}
.logo-title {
  font-size: 20px;
  line-height: 1.1;
  font-weight: 800;
  letter-spacing: 0;
}
.logo-subtitle {
  font-size: 11px;
  line-height: 1.2;
  color: rgba(255, 255, 255, 0.62);
  letter-spacing: 0.4px;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  padding: 12px 10px;
  background: transparent !important;
}
.sidebar-menu .el-menu-item {
  height: 48px;
  line-height: 48px;
  border-radius: var(--radius-sm);
  margin-bottom: 4px;
  color: rgba(255, 255, 255, 0.7) !important;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s ease;
  background: transparent !important;
}
.sidebar-menu .el-menu-item:hover {
  background: rgba(255, 255, 255, 0.08) !important;
  color: #fff !important;
}
.sidebar-menu .el-menu-item.is-active {
  background: linear-gradient(135deg, rgba(79, 70, 229, 0.6), rgba(6, 182, 212, 0.3)) !important;
  color: #fff !important;
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
}
.sidebar-menu .el-menu-item .el-icon {
  font-size: 18px;
  margin-right: 8px;
}

.sidebar-footer {
  padding: 16px;
  display: flex;
  justify-content: center;
}
.version-badge {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
  padding: 4px 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.06);
}

.header {
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 28px;
  height: 72px !important;
}
.header-title h2 {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.3px;
}

.user-avatar-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  transition: background 0.2s;
}
.user-avatar-wrap:hover {
  background: #f1f5f9;
}
.user-avatar {
  background: linear-gradient(135deg, var(--primary), var(--accent)) !important;
  color: #fff !important;
  font-weight: 600;
  font-size: 14px;
}
.user-name {
  color: var(--text-primary);
  font-weight: 500;
  font-size: 14px;
}

.main-content {
  background-color: var(--bg-main);
  padding: 24px 28px;
  overflow-y: auto;
}
</style>
