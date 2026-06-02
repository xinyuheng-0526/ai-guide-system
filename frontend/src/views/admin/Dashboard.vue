<template>
  <div class="dashboard">
    <!-- 顶部指标卡片 -->
    <div class="metrics-row">
      <div class="metric-card">
        <div class="metric-icon blue">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
        </div>
        <div class="metric-info">
          <div class="metric-value">{{ data.total_visitors?.toLocaleString() }}</div>
          <div class="metric-label">累计服务人次</div>
        </div>
      </div>
      <div class="metric-card highlight">
        <div class="metric-icon white">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        </div>
        <div class="metric-info">
          <div class="metric-value">{{ data.today_visitors }}</div>
          <div class="metric-label">今日服务人次</div>
        </div>
      </div>
      <div class="metric-card">
        <div class="metric-icon green">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/></svg>
        </div>
        <div class="metric-info">
          <div class="metric-value">{{ data.avg_satisfaction }}</div>
          <div class="metric-label">平均满意度</div>
        </div>
      </div>
      <div class="metric-card">
        <div class="metric-icon purple">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
        </div>
        <div class="metric-info">
          <div class="metric-value">{{ data.total_questions?.toLocaleString() }}</div>
          <div class="metric-label">累计问答数</div>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-row">
      <div class="chart-card">
        <div class="chart-header">
          <h3>每日服务趋势</h3>
        </div>
        <div ref="trendChart" class="chart-container"></div>
      </div>
      <div class="chart-card">
        <div class="chart-header">
          <h3>游客情感分布</h3>
        </div>
        <div ref="emotionChart" class="chart-container"></div>
      </div>
    </div>

    <div class="charts-row">
      <div class="chart-card">
        <div class="chart-header">
          <h3>热门景点咨询</h3>
        </div>
        <div ref="spotChart" class="chart-container"></div>
      </div>
      <div class="chart-card">
        <div class="chart-header">
          <h3>服务时段分布</h3>
        </div>
        <div ref="hourChart" class="chart-container"></div>
      </div>
    </div>

    <!-- 热门问题 -->
    <div class="chart-card full-width">
      <div class="chart-header">
        <h3>热门问答 TOP 8</h3>
      </div>
      <div class="questions-list">
        <div
          v-for="(q, i) in data.popular_questions"
          :key="i"
          class="question-item"
        >
          <span class="rank" :class="{ top3: i < 3 }">{{ i + 1 }}</span>
          <span class="question-text">{{ q.question }}</span>
          <span class="question-count">{{ q.count }} 次</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { analyticsApi } from '../../api'

const data = ref({})
const trendChart = ref(null)
const emotionChart = ref(null)
const spotChart = ref(null)
const hourChart = ref(null)

async function loadData() {
  try {
    const { data: d } = await analyticsApi.getDashboard()
    data.value = d
    await nextTick()
    initCharts()
  } catch (err) {
    console.error('Dashboard error:', err)
  }
}

function initCharts() {
  const chartTextColor = '#6b7280'

  if (trendChart.value) {
    const chart = echarts.init(trendChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: '#e5e7eb', textStyle: { color: '#1a1a2e', fontSize: 12 } },
      grid: { left: 45, right: 20, bottom: 30, top: 15 },
      xAxis: { type: 'category', data: (data.value.daily_trend || []).map(d => d.date), axisLine: { lineStyle: { color: '#e5e7eb' }}, axisLabel: { color: chartTextColor, fontSize: 11 }},
      yAxis: { type: 'value', splitLine: { lineStyle: { color: '#f3f4f6' }}, axisLabel: { color: chartTextColor, fontSize: 11 }},
      series: [{
        type: 'line',
        data: (data.value.daily_trend || []).map(d => d.count),
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(91,106,191,0.25)' },
          { offset: 1, color: 'rgba(91,106,191,0.02)' },
        ])},
        itemStyle: { color: '#5b6abf' },
        lineStyle: { width: 2.5 },
      }],
    })
  }

  if (emotionChart.value) {
    const chart = echarts.init(emotionChart.value)
    const colors = ['#67c23a', '#909399', '#e6a23c', '#f56c6c', '#c45656']
    chart.setOption({
      tooltip: { trigger: 'item', backgroundColor: '#fff', borderColor: '#e5e7eb', textStyle: { color: '#1a1a2e', fontSize: 12 } },
      legend: { bottom: 0, textStyle: { color: chartTextColor, fontSize: 11 } },
      series: [{
        type: 'pie',
        radius: ['45%', '72%'],
        center: ['50%', '45%'],
        label: { show: false },
        emphasis: { label: { show: true, fontWeight: 'bold', fontSize: 13 } },
        data: (data.value.emotion_distribution || []).map((d, i) => ({
          name: d.label || d.emotion,
          value: d.count,
          itemStyle: { color: colors[i % colors.length] },
        })),
      }],
    })
  }

  if (spotChart.value) {
    const chart = echarts.init(spotChart.value)
    const spots = data.value.spot_popularity || []
    chart.setOption({
      tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: '#e5e7eb', textStyle: { color: '#1a1a2e', fontSize: 12 } },
      grid: { left: 100, right: 30, bottom: 20, top: 10 },
      xAxis: { type: 'value', splitLine: { lineStyle: { color: '#f3f4f6' }}, axisLabel: { color: chartTextColor, fontSize: 11 }},
      yAxis: { type: 'category', data: spots.map(s => s.spot).reverse(), axisLabel: { color: chartTextColor, fontSize: 11 }},
      series: [{
        type: 'bar',
        data: spots.map(s => s.count).reverse(),
        barWidth: 14,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#5b6abf' },
            { offset: 1, color: '#7c8adb' },
          ]),
          borderRadius: [0, 4, 4, 0],
        },
      }],
    })
  }

  if (hourChart.value) {
    const chart = echarts.init(hourChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: '#e5e7eb', textStyle: { color: '#1a1a2e', fontSize: 12 } },
      grid: { left: 45, right: 20, bottom: 30, top: 15 },
      xAxis: { type: 'category', data: (data.value.hourly_distribution || []).map(d => d.hour + ':00'), axisLine: { lineStyle: { color: '#e5e7eb' }}, axisLabel: { color: chartTextColor, fontSize: 11 }},
      yAxis: { type: 'value', splitLine: { lineStyle: { color: '#f3f4f6' }}, axisLabel: { color: chartTextColor, fontSize: 11 }},
      series: [{
        type: 'bar',
        data: (data.value.hourly_distribution || []).map(d => d.count),
        barWidth: 14,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#7c8adb' },
            { offset: 1, color: '#5b6abf' },
          ]),
          borderRadius: [4, 4, 0, 0],
        },
      }],
    })
  }

  window.addEventListener('resize', () => {
    echarts.getInstanceByDom(trendChart.value)?.resize()
    echarts.getInstanceByDom(emotionChart.value)?.resize()
    echarts.getInstanceByDom(spotChart.value)?.resize()
    echarts.getInstanceByDom(hourChart.value)?.resize()
  })
}

onMounted(loadData)
</script>

<style scoped>
.dashboard { padding: 0; }

.metrics-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.metric-card {
  background: var(--bg-card);
  border-radius: var(--radius);
  padding: 20px;
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 16px;
  transition: box-shadow 0.2s;
}

.metric-card:hover {
  box-shadow: var(--shadow-md);
}

.metric-card.highlight {
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
  color: white;
  border: none;
}

.metric-card.highlight .metric-label { color: rgba(255,255,255,0.75); }

.metric-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.metric-icon.blue { background: #eff6ff; color: #3b82f6; }
.metric-icon.green { background: #f0fdf4; color: #22c55e; }
.metric-icon.purple { background: #f5f3ff; color: #8b5cf6; }
.metric-icon.white { background: rgba(255,255,255,0.2); color: white; }

.metric-value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
}

.metric-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.chart-card {
  background: var(--bg-card);
  border-radius: var(--radius);
  padding: 20px;
  border: 1px solid var(--border);
}

.chart-card.full-width { width: 100%; }

.chart-header {
  margin-bottom: 12px;
}

.chart-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.chart-container { height: 280px; }

.questions-list { margin-top: 8px; }

.question-item {
  display: flex;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--border);
}

.question-item:last-child { border-bottom: none; }

.rank {
  width: 26px;
  height: 26px;
  line-height: 26px;
  text-align: center;
  border-radius: 6px;
  background: var(--bg-page);
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 600;
  margin-right: 12px;
}

.rank.top3 {
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  color: white;
}

.question-text {
  flex: 1;
  font-size: 14px;
  color: var(--text-primary);
}

.question-count {
  color: var(--text-muted);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
</style>
