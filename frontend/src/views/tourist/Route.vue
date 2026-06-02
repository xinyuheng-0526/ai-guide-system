<template>
  <div class="route-page">
    <div class="route-header">
      <h2>个性化路线推荐</h2>
      <p>根据您的兴趣，为您定制专属游览路线</p>
    </div>

    <!-- 筛选区域 -->
    <div class="filter-bar">
      <button
        v-for="item in interests"
        :key="item.value"
        class="filter-btn"
        :class="{ active: interest === item.value }"
        @click="interest = item.value; getRecommendation()"
      >
        <span class="filter-icon">{{ item.icon }}</span>
        {{ item.label }}
      </button>
    </div>

    <!-- 路线展示 -->
    <div v-if="route" class="route-content">
      <div class="route-title-bar">
        <h3>{{ route.name }}</h3>
        <p>{{ route.interest }} · {{ route.duration }}</p>
      </div>

      <div class="route-timeline">
        <div
          v-for="(spot, index) in route.spots"
          :key="index"
          class="timeline-item"
        >
          <div class="timeline-marker" :class="{ first: index === 0, last: index === route.spots.length - 1 }">
            <span class="marker-num">{{ index + 1 }}</span>
          </div>
          <div class="timeline-card">
            <div class="card-time" v-if="spot.time">{{ spot.time }}</div>
            <h4>{{ spot.name }}</h4>
            <p>{{ spot.desc }}</p>
          </div>
        </div>
      </div>

      <div class="route-tips" v-if="route.tips && route.tips.length">
        <h4>温馨提示</h4>
        <ul>
          <li v-for="(tip, index) in route.tips" :key="index">{{ tip }}</li>
        </ul>
      </div>
    </div>

    <!-- 所有路线概览 -->
    <div class="all-routes">
      <h3>所有路线</h3>
      <div class="routes-grid">
        <div
          v-for="r in allRoutes"
          :key="r.name"
          class="route-card"
          :class="{ active: route?.name === r.name }"
          @click="selectRoute(r)"
        >
          <div class="route-card-header">
            <h4>{{ r.name }}</h4>
            <span class="route-badge" v-if="route?.route_name === r.name">当前</span>
          </div>
          <p>{{ r.spots?.length || 0 }} 个景点 · {{ r.duration }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { routeApi } from '../../api'

const interest = ref('历史文化')
const route = ref(null)
const allRoutes = ref([])

const interests = [
  { value: '历史文化', label: '历史文化', icon: '🏛️' },
  { value: '自然风光', label: '自然风光', icon: '🌿' },
  { value: '亲子家庭', label: '亲子家庭', icon: '👨‍👩‍👧' },
  { value: '禅意体验', label: '禅意体验', icon: '🪷' },
]

async function getRecommendation() {
  try {
    const { data } = await routeApi.recommend({
      interest: interest.value,
      duration: '半天',
      age_group: '成人',
    })
    route.value = data
  } catch (err) {
    console.error('Route error:', err)
  }
}

async function loadAllRoutes() {
  try {
    const { data } = await routeApi.getAll()
    allRoutes.value = data.routes || []
  } catch (err) {
    console.error('Load routes error:', err)
  }
}

function selectRoute(r) {
  route.value = r
}

onMounted(() => {
  getRecommendation()
  loadAllRoutes()
})
</script>

<style scoped>
.route-page {
  padding: 28px 32px;
  max-width: 960px;
  margin: 0 auto;
}

.route-header {
  margin-bottom: 24px;
}

.route-header h2 {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
}

.route-header p {
  color: var(--text-muted);
  font-size: 13px;
  margin-top: 4px;
}

/* 筛选按钮 */
.filter-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.filter-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 14px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.filter-btn:hover {
  border-color: var(--primary-light);
  color: var(--primary);
}

.filter-btn.active {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
  box-shadow: 0 2px 8px rgba(91, 106, 191, 0.3);
}

.filter-icon {
  font-size: 16px;
}

/* 路线内容 */
.route-content {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: 28px;
  margin-bottom: 28px;
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
}

.route-title-bar {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}

.route-title-bar h3 {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.route-title-bar p {
  color: var(--text-muted);
  font-size: 13px;
}

/* 时间线 */
.route-timeline {
  position: relative;
}

.timeline-item {
  display: flex;
  gap: 16px;
  padding-bottom: 20px;
  position: relative;
}

.timeline-item:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 17px;
  top: 36px;
  bottom: 0;
  width: 2px;
  background: var(--border);
}

.timeline-marker {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--bg-page);
  border: 2px solid var(--primary-light);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  z-index: 1;
}

.timeline-marker.first {
  background: var(--primary);
  border-color: var(--primary);
}

.timeline-marker.first .marker-num {
  color: white;
}

.timeline-marker.last {
  background: #67c23a;
  border-color: #67c23a;
}

.timeline-marker.last .marker-num {
  color: white;
}

.marker-num {
  font-size: 13px;
  font-weight: 700;
  color: var(--primary);
}

.timeline-card {
  flex: 1;
  background: var(--bg-page);
  padding: 14px 18px;
  border-radius: var(--radius-sm);
  border-left: 3px solid var(--primary-light);
}

.card-time {
  font-size: 11px;
  color: var(--primary);
  font-weight: 600;
  margin-bottom: 4px;
}

.timeline-card h4 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.timeline-card p {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}

/* 温馨提示 */
.route-tips {
  margin-top: 24px;
  padding: 18px;
  background: #fffbeb;
  border-radius: var(--radius-sm);
  border: 1px solid #fde68a;
}

.route-tips h4 {
  font-size: 14px;
  font-weight: 600;
  color: #92400e;
  margin-bottom: 10px;
}

.route-tips li {
  font-size: 13px;
  color: #78350f;
  margin-bottom: 4px;
  line-height: 1.5;
}

/* 所有路线 */
.all-routes {
  margin-top: 8px;
}

.all-routes h3 {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 14px;
}

.routes-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}

.route-card {
  padding: 18px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.2s;
}

.route-card:hover {
  border-color: var(--primary-light);
  box-shadow: var(--shadow-md);
}

.route-card.active {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(91, 106, 191, 0.15);
}

.route-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.route-card-header h4 {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.route-badge {
  font-size: 11px;
  padding: 1px 8px;
  background: var(--primary);
  color: white;
  border-radius: 4px;
  font-weight: 500;
}

.route-card p {
  font-size: 12px;
  color: var(--text-muted);
}
</style>
