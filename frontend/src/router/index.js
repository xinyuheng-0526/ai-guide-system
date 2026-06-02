import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/chat',
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('../views/tourist/Chat.vue'),
    meta: { title: 'AI导游', layout: 'tourist' },
  },
  {
    path: '/map',
    name: 'Map',
    component: () => import('../views/tourist/Map.vue'),
    meta: { title: '景点导览', layout: 'tourist' },
  },
  {
    path: '/route',
    name: 'Route',
    component: () => import('../views/tourist/Route.vue'),
    meta: { title: '路线推荐', layout: 'tourist' },
  },
  {
    path: '/admin/login',
    name: 'AdminLogin',
    component: () => import('../views/AdminLogin.vue'),
    meta: { title: '管理员登录' },
  },
  {
    path: '/admin',
    redirect: '/admin/dashboard',
  },
  {
    path: '/admin/dashboard',
    name: 'Dashboard',
    component: () => import('../views/admin/Dashboard.vue'),
    meta: { title: '数据大屏', layout: 'admin', requiresAuth: true },
  },
  {
    path: '/admin/knowledge',
    name: 'Knowledge',
    component: () => import('../views/admin/Knowledge.vue'),
    meta: { title: '知识库管理', layout: 'admin', requiresAuth: true },
  },
  {
    path: '/admin/avatar',
    name: 'Avatar',
    component: () => import('../views/admin/Avatar.vue'),
    meta: { title: '数字人管理', layout: 'admin', requiresAuth: true },
  },
  {
    path: '/admin/analytics',
    name: 'Analytics',
    component: () => import('../views/admin/Analytics.vue'),
    meta: { title: '游客分析', layout: 'admin', requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth) {
    const token = localStorage.getItem('admin_token')
    if (!token || !token.startsWith('admin_')) {
      return next({ path: '/admin/login', query: { redirect: to.fullPath } })
    }
  }
  next()
})

export default router
