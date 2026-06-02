<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-logo">
        <span>灵</span>
      </div>
      <h2>管理后台登录</h2>
      <p class="login-sub">灵山胜境 · AI 数字人智慧导览系统</p>

      <div class="login-form">
        <div class="input-group">
          <input
            v-model="password"
            type="password"
            class="login-input"
            placeholder="请输入管理员密码"
            @keyup.enter="handleLogin"
            :disabled="loading"
          />
        </div>
        <p v-if="error" class="login-error">{{ error }}</p>
        <button class="login-btn" @click="handleLogin" :disabled="loading || !password">
          {{ loading ? '验证中...' : '登 录' }}
        </button>
      </div>

      <router-link to="/chat" class="back-link">
        ← 返回游客端
      </router-link>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()
const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleLogin() {
  if (!password.value) return
  error.value = ''
  loading.value = true

  try {
    const resp = await fetch('/api/admin/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password: password.value }),
    })

    if (resp.ok) {
      const data = await resp.json()
      localStorage.setItem('admin_token', data.token)
      router.push(route.query.redirect || '/admin/dashboard')
    } else {
      error.value = '密码错误，请重试'
    }
  } catch {
    error.value = '连接服务器失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #3f4f9e 100%);
}

.login-card {
  background: var(--bg-card, #fff);
  border-radius: 20px;
  padding: 48px 40px;
  width: 380px;
  text-align: center;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-logo {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, var(--primary, #5b6abf), var(--primary-light, #7c8adb));
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
  box-shadow: 0 8px 24px rgba(91, 106, 191, 0.35);
}

.login-logo span {
  color: white;
  font-size: 28px;
  font-weight: 800;
}

h2 {
  font-size: 22px;
  color: var(--text-primary, #1a1a2e);
  margin-bottom: 4px;
}

.login-sub {
  font-size: 13px;
  color: var(--text-muted, #9ca3af);
  margin-bottom: 32px;
}

.login-form {
  margin-bottom: 24px;
}

.input-group {
  margin-bottom: 12px;
}

.login-input {
  width: 100%;
  padding: 14px 18px;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 12px;
  font-size: 14px;
  color: var(--text-primary, #1a1a2e);
  background: var(--bg-page, #f0f2f5);
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
  font-family: inherit;
  box-sizing: border-box;
}

.login-input:focus {
  border-color: var(--primary-light, #7c8adb);
  box-shadow: 0 0 0 3px rgba(91, 106, 191, 0.12);
}

.login-input::placeholder {
  color: var(--text-muted, #9ca3af);
}

.login-error {
  color: #ef4444;
  font-size: 13px;
  margin-bottom: 8px;
  text-align: left;
}

.login-btn {
  width: 100%;
  padding: 14px;
  background: linear-gradient(135deg, var(--primary, #5b6abf), var(--primary-light, #7c8adb));
  color: white;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.login-btn:hover {
  box-shadow: 0 6px 20px rgba(91, 106, 191, 0.4);
  transform: translateY(-1px);
}

.login-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  transform: none;
}

.back-link {
  font-size: 13px;
  color: var(--text-muted, #9ca3af);
  text-decoration: none;
  transition: color 0.2s;
}

.back-link:hover {
  color: var(--primary, #5b6abf);
}
</style>
