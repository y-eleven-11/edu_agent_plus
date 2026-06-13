import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  { path: '/login', name: 'Login', component: () => import('@/views/LoginView.vue'), meta: { guest: true } },
  { path: '/', name: 'Dashboard', component: () => import('@/views/DashboardView.vue') },
  { path: '/chat', name: 'Chat', component: () => import('@/views/ChatView.vue') },
  { path: '/question', name: 'Question', component: () => import('@/views/QuestionView.vue') },
  { path: '/resources', name: 'Resources', component: () => import('@/views/ResourcesView.vue') },
  { path: '/homework', name: 'Homework', component: () => import('@/views/HomeworkView.vue') },
  { path: '/assignments', name: 'Assignments', component: () => import('@/views/AssignmentsView.vue') },
  { path: '/classrooms', name: 'Classrooms', component: () => import('@/views/ClassroomsView.vue'), meta: { teacherOnly: true } },
  { path: '/student-space', name: 'StudentSpace', component: () => import('@/views/StudentSpaceView.vue'), meta: { studentOnly: true } },
  { path: '/course', name: 'Course', component: () => import('@/views/CourseView.vue') },
  { path: '/review', name: 'Review', component: () => import('@/views/ReviewView.vue') },
  { path: '/admin/users', name: 'AdminUsers', component: () => import('@/views/UserManagementView.vue'), meta: { adminOnly: true } },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  if (!to.meta.guest && !userStore.isLoggedIn) {
    next('/login')
  } else if (to.path === '/' && userStore.userInfo?.role === 'student') {
    next('/student-space')
  } else if (to.meta.adminOnly && userStore.userInfo?.role !== 'admin') {
    next('/')
  } else if (to.meta.teacherOnly && userStore.userInfo?.role === 'student') {
    next('/student-space')
  } else if (to.meta.studentOnly && userStore.userInfo?.role !== 'student') {
    next('/')
  } else {
    next()
  }
})

export default router
