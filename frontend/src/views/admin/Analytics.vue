<template>
  <div class="analytics-page">
    <!-- 情感概览 -->
    <div class="overview-cards">
      <div class="overview-card satisfaction">
        <div class="card-icon">⭐</div>
        <div class="card-info">
          <div class="card-value">{{ report.satisfaction || 0 }}</div>
          <div class="card-label">满意度评分</div>
        </div>
      </div>
      <div class="overview-card" v-for="e in emotionCards" :key="e.key" :class="e.key">
        <div class="card-icon">{{ e.icon }}</div>
        <div class="card-info">
          <div class="card-value">{{ getEmotionCount(e.key) }}</div>
          <div class="card-label">{{ e.label }}</div>
        </div>
      </div>
    </div>

    <!-- 情感趋势 + 情感分布 -->
    <div class="chart-row">
      <div class="chart-card">
        <h3>📈 情感趋势（近7天）</h3>
        <div ref="trendChart" class="chart-container"></div>
      </div>
      <div class="chart-card">
        <h3>😊 情感分布</h3>
        <div ref="pieChart" class="chart-container"></div>
      </div>
    </div>

    <!-- 游客热词 -->
    <div class="chart-card">
      <h3>🔥 游客关注热词 Top 20</h3>
      <div class="word-cloud">
        <span
          v-for="(w, i) in report.hot_words?.slice(0, 20) || []"
          :key="i"
          class="word-tag"
          :style="{ fontSize: getWordSize(w.count) + 'px', opacity: 0.6 + (i < 5 ? 0.4 : 0) }"
        >{{ w.word }}</span>
      </div>
    </div>

    <!-- 服务建议 -->
    <div class="suggestions-card">
      <h3>💡 数据驱动服务建议</h3>
      <div class="suggestion-list">
        <div class="suggestion-item" v-for="(s, i) in report.suggestions || []" :key="i">
          <div class="suggestion-tag">建议{{ i + 1 }}</div>
          <p>{{ s }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

const report = ref({})
const trendChart = ref(null)
const pieChart = ref(null)

const emotionCards = [
  { key: 'positive', label: '积极/满意', icon: '😊' },
  { key: 'neutral', label: '中性', icon: '😌' },
  { key: 'curious', label: '好奇/探索', icon: '🤔' },
  { key: 'confused', label: '困惑/求助', icon: '😵' },
  { key: 'negative', label: '消极/不满', icon: '😔' },
]

const emotionColors = {
  positive: '#22c55e',
  neutral: '#9ca3af',
  curious: '#f59e0b',
  confused: '#8b5cf6',
  negative: '#ef4444',
}

function getEmotionCount(emotion) {
  const item = (report.value.emotion_distribution || []).find(d => d.emotion === emotion)
  return item?.count || 0
}

function getWordSize(count) {
  const max = report.value.hot_words?.[0]?.count || 1
  return 14 + Math.round((count / max) * 18)
}

async function loadReport() {
  try {
    const { data } = await axios.get('/api/analytics/sentiment_report')
    if (data.success) {
      report.value = data
      await nextTick()
      initCharts()
    }
  } catch (err) {
    console.error('Report load error:', err)
  }
}

function initCharts() {
  const r = report.value

  // 情感趋势图
  if (trendChart.value && r.emotion_trend?.length) {
    const chart = echarts.init(trendChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: 50, right: 20, bottom: 30, top: 20 },
      xAxis: {
        type: 'category',
        data: r.emotion_trend.map(d => d.date),
        axisLabel: { color: '#6b7280', fontSize: 11 },
      },
      yAxis: {
        type: 'value',
        name: '积极率%',
        max: 100,
        splitLine: { lineStyle: { color: '#f3f4f6' } },
        axisLabel: { color: '#6b7280' },
      },
      series: [{
        type: 'line',
        data: r.emotion_trend.map(d => d.positive_rate),
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(34,197,94,0.3)' },
            { offset: 1, color: 'rgba(34,197,94,0.02)' },
          ]),
        },
        itemStyle: { color: '#22c55e' },
        lineStyle: { width: 3 },
      }],
    })
  }

  // 情感饼图
  if (pieChart.value && r.emotion_distribution?.length) {
    const chart = echarts.init(pieChart.value)
    const labelMap = { positive: '积极', neutral: '中性', curious: '好奇', confused: '困惑', negative: '消极' }
    chart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        label: { formatter: '{b}\n{d}%', fontSize: 11 },
        data: r.emotion_distribution.map(d => ({
          name: labelMap[d.emotion] || d.emotion,
          value: d.count,
          itemStyle: { color: emotionColors[d.emotion] || '#9ca3af' },
        })),
      }],
    })
  }
}

onMounted(loadReport)
</script>

<style scoped>
.overview-cards {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.overview-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--bg-card);
  border-radius: var(--radius);
  border: 1px solid var(--border);
  transition: box-shadow 0.2s;
}

.overview-card:hover { box-shadow: var(--shadow-md); }

.card-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 17px;
  flex-shrink: 0;
}

.overview-card.satisfaction .card-icon { background: #fffbeb; }
.overview-card.positive .card-icon { background: #f0fdf4; }
.overview-card.neutral .card-icon { background: var(--bg-page); }
.overview-card.curious .card-icon { background: #fffbeb; }
.overview-card.confused .card-icon { background: #f5f3ff; }
.overview-card.negative .card-icon { background: #fef2f2; }

.card-value { font-size: 22px; font-weight: 700; line-height: 1.2; }
.overview-card.satisfaction .card-value { color: #f59e0b; }
.overview-card.positive .card-value { color: #22c55e; }
.overview-card.negative .card-value { color: #ef4444; }
.overview-card.curious .card-value { color: #f59e0b; }
.overview-card.confused .card-value { color: #8b5cf6; }
.card-label { font-size: 11px; color: var(--text-muted); margin-top: 2px; }

.chart-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }

.chart-card {
  background: var(--bg-card);
  border-radius: var(--radius);
  padding: 20px;
  border: 1px solid var(--border);
  margin-bottom: 16px;
}

.chart-card h3 { font-size: 15px; font-weight: 600; margin-bottom: 12px; }
.chart-container { height: 280px; }

.word-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  padding: 16px;
  background: var(--bg-page);
  border-radius: var(--radius-sm);
}

.word-tag {
  color: var(--primary);
  font-weight: 600;
  cursor: default;
  transition: all 0.2s;
}

.word-tag:hover { color: var(--primary-dark); transform: scale(1.1); }

.suggestions-card {
  background: var(--bg-card);
  border-radius: var(--radius);
  padding: 20px;
  border: 1px solid var(--border);
}

.suggestions-card h3 { font-size: 15px; font-weight: 600; margin-bottom: 16px; }

.suggestion-item {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  margin-bottom: 12px;
  padding: 14px;
  border-radius: var(--radius-sm);
  background: var(--bg-page);
}

.suggestion-item:last-child { margin-bottom: 0; }

.suggestion-tag {
  font-size: 11px;
  padding: 2px 10px;
  border-radius: 4px;
  font-weight: 500;
  flex-shrink: 0;
  background: #eff6ff;
  color: #3b82f6;
}

.suggestion-item p { font-size: 13px; color: var(--text-secondary); line-height: 1.6; }
</style>
