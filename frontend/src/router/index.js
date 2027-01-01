import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'
import { clearLogin } from '../auth/session'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { title: '工作台' } },
    {
      path: '/labs',
      name: 'labs',
      component: () => import('../views/LabsView.vue'),
      meta: { title: '实验室预约', hideContentTopline: true },
    },
    {
      path: '/reservations',
      name: 'reservations',
      component: () => import('../views/WorkspaceView.vue'),
      meta: { title: '我的预约' },
    },
    {
      path: '/help',
      name: 'help',
      component: () => import('../views/WorkspaceView.vue'),
      meta: { title: '使用帮助' },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/login.vue'),
      meta: { title: '登录', public: true },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('../views/register.vue'),
      meta: { title: '注册', public: true },
    },
    {
      path: '/manage',
      name: 'user-management',
      component: () => import('../views/UserManagementView.vue'),
      meta: { title: '用户管理', standalone: true, requiresAdmin: true },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to, from) => {
  const token = localStorage.getItem('token')
  if (!to.meta.public && !token) return { name: 'login' }
  if (!to.meta.requiresAdmin) return

  const denyEntry = () => (from.matched.length ? false : { name: 'home', replace: true })
  try {
    const response = await fetch('/api/auth/user', {
      headers: { Authorization: `Bearer ${token}` },
    })
    const result = await response.json().catch(() => null)
    if (localStorage.getItem('token') !== token) return false

    if (response.status === 401) {
      clearLogin()
      ElMessage.warning('登录已失效，请重新登录。')
      return { name: 'login', replace: true }
    }
    if (response.status === 403 || (response.ok && result?.status === 200 && typeof result?.data?.role === 'string' && result.data.role !== 'admin')) {
      ElMessage.warning('只有管理员可以进入用户管理。')
      return denyEntry()
    }
    if (response.ok && result?.status === 200 && result?.data?.role === 'admin') return
  } catch {
    if (localStorage.getItem('token') !== token) return false
  }

  ElMessage.warning('暂时无法确认管理权限，请稍后重试。')
  return denyEntry()
})

export default router
