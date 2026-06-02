import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// 对话
export const chatApi = {
  sendMessage(data) {
    return api.post('/chat/message', data)
  },
  sendVoice(formData) {
    return api.post('/chat/voice', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// 知识库
export const knowledgeApi = {
  list() {
    return api.get('/knowledge/list')
  },
  add(data) {
    return api.post('/knowledge/add', data)
  },
  upload(file, category = 'general') {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/knowledge/upload?category=${category}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  delete(id) {
    return api.delete(`/knowledge/${id}`)
  },
  rebuild() {
    return api.post('/knowledge/rebuild')
  },
}

// 数字人
export const avatarApi = {
  getConfig() {
    return api.get('/avatar/config')
  },
  updateConfig(data) {
    return api.put('/avatar/config', data)
  },
  getVoices() {
    return api.get('/avatar/voices')
  },
  getStyles() {
    return api.get('/avatar/styles')
  },
}

// 数据分析
export const analyticsApi = {
  getOverview() {
    return api.get('/analytics/overview')
  },
  getDashboard() {
    return api.get('/analytics/dashboard')
  },
  getRecent(limit = 50) {
    return api.get(`/analytics/recent?limit=${limit}`)
  },
}

// 路线推荐
export const routeApi = {
  recommend(data) {
    return api.post('/route/recommend', data)
  },
  getAll() {
    return api.get('/route/all')
  },
  getSpotInfo(name) {
    return api.get(`/route/spot/${name}`)
  },
}

export default api
