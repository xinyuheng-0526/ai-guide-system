<template>
  <div class="app-container">
    <!-- 游客端导航 -->
    <nav v-if="isTourist" class="tourist-nav">
      <div class="nav-inner">
        <div class="nav-brand" @click="goAdmin">
          <div class="brand-logo">
            <div class="logo-text">灵</div>
          </div>
          <div class="brand-info">
            <span class="brand-name">灵山胜境</span>
            <span class="brand-sub">AI 数字人智慧导览</span>
          </div>
        </div>
        <div class="nav-links">
          <router-link to="/chat" class="nav-item">
            <el-icon><ChatDotRound /></el-icon>
            <span>智能问答</span>
          </router-link>
          <router-link to="/map" class="nav-item">
            <el-icon><MapLocation /></el-icon>
            <span>景点导览</span>
          </router-link>
          <router-link to="/route" class="nav-item">
            <el-icon><Guide /></el-icon>
            <span>路线推荐</span>
          </router-link>
        </div>
      </div>
    </nav>

    <!-- 管理后台布局 -->
    <div v-if="isAdmin" class="admin-layout">
      <aside class="admin-sidebar">
        <div class="sidebar-brand">
          <div class="sidebar-logo">灵</div>
          <div class="sidebar-title">
            <span class="title-main">灵山胜境</span>
            <span class="title-sub">管理后台</span>
          </div>
        </div>

        <div class="sidebar-menu">
          <router-link to="/admin/dashboard" class="menu-item" :class="{ active: currentRoute === '/admin/dashboard' }">
            <el-icon><DataAnalysis /></el-icon>
            <span>数据大屏</span>
          </router-link>
          <router-link to="/admin/knowledge" class="menu-item" :class="{ active: currentRoute === '/admin/knowledge' }">
            <el-icon><Collection /></el-icon>
            <span>知识库管理</span>
          </router-link>
          <router-link to="/admin/avatar" class="menu-item" :class="{ active: currentRoute === '/admin/avatar' }">
            <el-icon><User /></el-icon>
            <span>数字人管理</span>
          </router-link>
          <router-link to="/admin/analytics" class="menu-item" :class="{ active: currentRoute === '/admin/analytics' }">
            <el-icon><TrendCharts /></el-icon>
            <span>游客分析</span>
          </router-link>
        </div>

        <div class="sidebar-footer">
          <router-link to="/chat" class="back-btn" @click="logout">
            <el-icon><Back /></el-icon>
            <span>退出登录</span>
          </router-link>
        </div>
      </aside>

      <main class="admin-main">
        <div class="admin-header">
          <h2>{{ pageTitle }}</h2>
          <div class="header-time">{{ currentTime }}</div>
        </div>
        <div class="admin-content">
          <router-view />
        </div>
      </main>
    </div>

    <!-- 游客端内容 -->
    <main v-else class="tourist-main">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const isAdmin = computed(() => route.path.startsWith('/admin') && route.path !== '/admin/login')
const isTourist = computed(() => !route.path.startsWith('/admin') || route.path === '/admin/login')
const currentRoute = computed(() => route.path)

const pageTitles = {
  '/admin/dashboard': '数据大屏',
  '/admin/knowledge': '知识库管理',
  '/admin/avatar': '数字人管理',
  '/admin/analytics': '游客分析',
}
const pageTitle = computed(() => pageTitles[currentRoute.value] || '管理后台')

const currentTime = ref('')
let timer = null
function updateTime() {
  const d = new Date()
  currentTime.value = d.toLocaleString('zh-CN', { hour12: false })
}
onMounted(() => { updateTime(); timer = setInterval(updateTime, 1000) })
onUnmounted(() => clearInterval(timer))

function logout() {
  localStorage.removeItem('admin_token')
}

function goAdmin() {
  router.push('/admin/login')
}
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }

:root {
  --primary: #5b6abf;
  --primary-light: #7c8adb;
  --primary-dark: #3f4f9e;
  --accent: #e8a838;
  --bg-page: #f0f2f5;
  --bg-card: #ffffff;
  --text-primary: #1a1a2e;
  --text-secondary: #6b7280;
  --text-muted: #9ca3af;
  --border: #e5e7eb;
  --shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
  --shadow-md: 0 4px 6px rgba(0,0,0,0.05), 0 2px 4px rgba(0,0,0,0.04);
  --shadow-lg: 0 10px 25px rgba(0,0,0,0.08);
  --radius: 12px;
  --radius-sm: 8px;
  --radius-lg: 16px;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  background: var(--bg-page);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
}

.app-container { min-height: 100vh; }

/* ============ 游客端导航 ============ */
.tourist-nav {
  background: linear-gradient(135deg, #2d3561 0%, #3f4f9e 50%, #5b6abf 100%);
  box-shadow: 0 2px 20px rgba(45,53,97,0.3);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-inner {
  max-width: 1280px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  height: 64px;
}

.nav-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
}

.brand-logo {
  width: 38px;
  height: 38px;
  background: rgba(255,255,255,0.15);
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,0.2);
}

.logo-text {
  color: white;
  font-size: 18px;
  font-weight: 800;
}

.brand-info {
  display: flex;
  flex-direction: column;
}

.brand-name {
  color: white;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 1px;
}

.brand-sub {
  color: rgba(255,255,255,0.6);
  font-size: 11px;
  letter-spacing: 0.5px;
}

.nav-links {
  display: flex;
  gap: 4px;
  align-items: center;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 8px 16px;
  color: rgba(255,255,255,0.75);
  text-decoration: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  transition: all 0.25s;
}

.nav-item:hover {
  background: rgba(255,255,255,0.12);
  color: white;
}

.nav-item.router-link-active {
  background: rgba(255,255,255,0.18);
  color: white;
  box-shadow: 0 0 0 1px rgba(255,255,255,0.15);
}

.tourist-main {
  height: calc(100vh - 64px);
  overflow-y: auto;
  overflow-x: hidden;
  scroll-behavior: smooth;
}

/* ============ 管理后台布局 ============ */
.admin-layout { display: flex; min-height: 100vh; }

.admin-sidebar {
  width: 240px;
  background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
  color: white;
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 0; left: 0; bottom: 0;
  z-index: 100;
  box-shadow: 4px 0 20px rgba(0,0,0,0.15);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 24px 20px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}

.sidebar-logo {
  width: 40px;
  height: 40px;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 800;
  box-shadow: 0 4px 12px rgba(91,106,191,0.3);
}

.sidebar-title {
  display: flex;
  flex-direction: column;
}

.title-main {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.title-sub {
  font-size: 11px;
  color: rgba(255,255,255,0.45);
  margin-top: 2px;
}

.sidebar-menu {
  flex: 1;
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  color: rgba(255,255,255,0.6);
  text-decoration: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s;
}

.menu-item:hover {
  background: rgba(255,255,255,0.06);
  color: rgba(255,255,255,0.9);
}

.menu-item.active {
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  color: white;
  box-shadow: 0 4px 12px rgba(91,106,191,0.3);
}

.sidebar-footer {
  padding: 16px 12px;
  border-top: 1px solid rgba(255,255,255,0.08);
}

.back-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  color: rgba(255,255,255,0.5);
  text-decoration: none;
  font-size: 13px;
  border-radius: var(--radius-sm);
  transition: all 0.2s;
}

.back-btn:hover {
  background: rgba(255,255,255,0.06);
  color: rgba(255,255,255,0.8);
}

.admin-main {
  flex: 1;
  margin-left: 240px;
  background: var(--bg-page);
  min-height: 100vh;
}

.admin-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 32px;
  background: white;
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow);
}

.admin-header h2 {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}

.header-time {
  font-size: 13px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.admin-content {
  padding: 24px 32px;
}

/* ============ 手机端响应式 ============ */
@media (max-width: 768px) {
  /* 导航栏紧凑 */
  .nav-inner { padding: 0 10px; height: 44px; }
  .tourist-main { height: calc(100vh - 44px); overflow: hidden; position: relative; }
  .tourist-main > * { height: 100%; }
  .brand-info { display: none; }
  .nav-item { padding: 6px 10px; font-size: 12px; }
  .nav-item span:last-child { display: none; } /* 只显示图标 */
  .nav-item .el-icon { font-size: 18px; }

  /* 管理后台侧边栏折叠 */
  .admin-sidebar { width: 60px; }
  .sidebar-brand { padding: 16px 10px; justify-content: center; }
  .sidebar-title { display: none; }
  .menu-item span { display: none; }
  .menu-item { justify-content: center; padding: 12px; }
  .sidebar-footer span { display: none; }
  .admin-main { margin-left: 60px; }
  .admin-header { padding: 16px; }
  .admin-content { padding: 16px; }
}
</style>
