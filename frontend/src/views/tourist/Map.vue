<template>
  <div class="map-page">
    <div class="map-header">
      <div class="header-text">
        <h2>景点导览</h2>
        <p>灵山胜境 · 拈花湾禅意小镇</p>
      </div>
      <div class="header-stats">
        <div class="stat-item">
          <span class="stat-num">{{ lingshanSpots.length + nianhuawanSpots.length }}</span>
          <span class="stat-label">景点</span>
        </div>
      </div>
    </div>

    <div class="area-tabs">
      <button
        class="tab-btn"
        :class="{ active: activeArea === 'lingshan' }"
        @click="activeArea = 'lingshan'"
      >
        灵山胜境
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeArea === 'nianhuawan' }"
        @click="activeArea = 'nianhuawan'"
      >
        拈花湾
      </button>
    </div>

    <div class="spots-grid">
      <div
        v-for="spot in (activeArea === 'lingshan' ? lingshanSpots : nianhuawanSpots)"
        :key="spot.id"
        class="spot-card"
        @click="showDetail(spot)"
      >
        <div class="spot-icon" :style="{ background: spot.iconColor || '#5b6abf' }">{{ spot.icon }}</div>
        <div class="spot-info">
          <h3>{{ spot.name }}</h3>
          <p class="spot-desc">{{ spot.shortDesc }}</p>
          <div class="spot-meta">
            <span class="meta-tag">{{ spot.id }}</span>
            <span class="meta-open">{{ spot.openInfo }}</span>
          </div>
        </div>
        <div class="spot-arrow">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
        </div>
      </div>
    </div>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" :title="currentSpot?.name" width="600px" class="spot-dialog">
      <div v-if="currentSpot" class="spot-detail">
        <div class="detail-hero" :style="{ background: currentSpot.iconColor || '#5b6abf' }">
          <span class="detail-icon">{{ currentSpot.icon }}</span>
          <span class="detail-name">{{ currentSpot.name }}</span>
        </div>
        <div class="detail-body">
          <div class="detail-row">
            <span class="detail-label">位置</span>
            <span class="detail-value">{{ currentSpot.location }}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label">功能</span>
            <span class="detail-value">{{ currentSpot.function }}</span>
          </div>
          <div class="detail-row">
            <span class="detail-label">开放时间</span>
            <span class="detail-value">{{ currentSpot.openInfo }}</span>
          </div>
          <div class="detail-section">
            <h4>景点介绍</h4>
            <p>{{ currentSpot.description }}</p>
          </div>
          <div class="detail-section">
            <h4>游玩亮点</h4>
            <p>{{ currentSpot.highlights }}</p>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const activeArea = ref('lingshan')
const detailVisible = ref(false)
const currentSpot = ref(null)

const lingshanSpots = [
  { id: 'LS-001', name: '灵山大照壁', icon: '🏛️', iconColor: '#e6a23c', shortDesc: '华夏第一壁，赵朴初题字', location: '景区入口处', function: '景区标志性门户、文化序章', description: '长39.8米，高7米，采用优质青石雕刻而成，被誉为"华夏第一壁"。赵朴初先生亲笔题写鎏金"灵山胜境"四字。', openInfo: '全天开放', highlights: '打卡合影，拍摄湖光壁影同框美景' },
  { id: 'LS-002', name: '五明桥', icon: '🌉', iconColor: '#67c23a', shortDesc: '五座汉白玉石桥', location: '大照壁北侧', function: '佛教智慧象征、通行步道', description: '5座石拱桥并列排布，桥身采用汉白玉雕刻，代表佛教五种核心智慧。', openInfo: '全天开放，免费通行', highlights: '漫步过桥，在行走中体悟五明智慧' },
  { id: 'LS-003', name: '佛足坛', icon: '🙏', iconColor: '#f56c6c', shortDesc: '佛祖真身脚印复刻', location: '五明桥北侧', function: '祈福朝圣、佛教象征', description: '巨型佛足印一对，足心刻有32种吉祥图案，象征"佛足所至，佛光普照"。', openInfo: '全天开放', highlights: '亲手触摸足心吉祥图案，寄托祈福心愿' },
  { id: 'LS-004', name: '五智门', icon: '⛩️', iconColor: '#409eff', shortDesc: '五门六柱石牌坊', location: '佛足坛北侧', function: '核心景区门户、智慧象征', description: '高16.8米，宽35米，五门象征五方五佛，六柱代表六度波罗蜜。', openInfo: '全天开放', highlights: '穿门祈福，感受佛教建筑恢弘气势' },
  { id: 'LS-005', name: '菩提大道', icon: '🌳', iconColor: '#67c23a', shortDesc: '印度正宗菩提树禅意步道', location: '五智门北侧', function: '朝圣步道、禅意景观', description: '长约250米，两侧种植近百棵从印度引进的正宗菩提树，形成天然禅意拱廊。', openInfo: '全天开放', highlights: '春季菩提花开时景致绝美' },
  { id: 'LS-006', name: '九龙灌浴', icon: '⛲', iconColor: '#409eff', shortDesc: '花开见佛，动态音乐喷泉', location: '菩提大道北端', function: '动态景观、佛教诞生故事演绎', description: '总高27.2米，核心为7.2米高鎏金太子佛。表演展现"九龙吐水"祥瑞景象。', openInfo: '平日10:00/11:30/13:30/15:00', highlights: '观赏动态喷泉表演，接取"圣水"' },
  { id: 'LS-007', name: '降魔浮雕', icon: '🎨', iconColor: '#e6a23c', shortDesc: '佛陀降魔成道巨型石雕', location: '九龙灌浴北侧', function: '佛教故事展示、艺术景观', description: '长26米，高4.6米巨型石雕，再现佛陀战胜魔王波旬的成道历程。', openInfo: '全天开放', highlights: '观赏精湛浮雕艺术，了解佛教禅理' },
  { id: 'LS-008', name: '阿育王柱', icon: '🏛️', iconColor: '#909399', shortDesc: '古印度石柱复刻', location: '降魔浮雕北侧', function: '佛教文化象征、地标景观', description: '通高16.9米，重180吨，柱头四头狮子朝向四方，象征佛法传播。', openInfo: '全天开放', highlights: '瞻仰巨型石柱，了解佛教东传历史' },
  { id: 'LS-009', name: '百子戏弥勒', icon: '😄', iconColor: '#f56c6c', shortDesc: '百名孩童嬉戏弥勒', location: '阿育王柱与禅寺之间', function: '祈福景观、民俗文化', description: '高3米，宽7.8米青铜群雕，弥勒佛袒胸露腹、笑容满面，百名孩童形态各异。', openInfo: '全天开放', highlights: '摸弥勒肚皮，享一生福气' },
  { id: 'LS-010', name: '祥符禅寺', icon: '🔔', iconColor: '#e6a23c', shortDesc: '唐代千年古刹', location: '灵山大佛基座之下', function: '宗教活动、千年古刹瞻仰', description: '始建于唐贞观年间，钟楼悬挂12.8吨祥符禅钟，寺内有千年古银杏。', openInfo: '全天开放', highlights: '聆听祥符禅钟，观赏千年银杏' },
  { id: 'LS-011', name: '灵山大佛', icon: '🙏', iconColor: '#f56c6c', shortDesc: '88米世界最高青铜佛像', location: '景区最高处', function: '景区核心地标', description: '通高88米，含台基总高101.5米，耗铜量725吨，世界最高露天青铜释迦牟尼立像。', openInfo: '8:00-17:00', highlights: '登顶抱佛脚，俯瞰太湖全景' },
  { id: 'LS-013', name: '灵山梵宫', icon: '✨', iconColor: '#e6a23c', shortDesc: '东方卢浮宫，佛教艺术殿堂', location: '灵山胜境西侧', function: '佛教艺术殿堂', description: '建筑面积72000㎡，汇集东阳木雕、琉璃、油画等传统工艺。《灵山吉祥颂》演出。', openInfo: '9:00-17:00', highlights: '星空穹顶、琉璃华藏世界、吉祥颂演出' },
  { id: 'LS-014', name: '五印坛城', icon: '🏯', iconColor: '#409eff', shortDesc: '小布达拉宫，藏传佛教', location: '香水海中央', function: '藏传佛教文化展示', description: '五层重檐楼宇，藏式碉楼风格，白墙红边金顶，转经廊有108个转经筒。', openInfo: '9:00-17:00', highlights: '转经筒祈福，俯瞰香水海全景' },
]

const nianhuawanSpots = [
  { id: 'NH-001', name: '拈花广场', icon: '🌸', iconColor: '#f56c6c', shortDesc: '拈花微笑主题雕塑', location: '小镇入口', function: '小镇门户、集散休憩', description: '占地8000㎡，中央矗立12米高"拈花微笑"鎏金青铜雕塑。', openInfo: '9:00-21:30', highlights: '与拈花微笑雕塑合影' },
  { id: 'NH-002', name: '梵天花海', icon: '🌻', iconColor: '#67c23a', shortDesc: '四季花海，自然之美', location: '小镇西侧', function: '自然景观观赏', description: '总占地30000㎡，种植格桑花、波斯菊等多种花卉，四季有花。', openInfo: '9:00-21:30', highlights: '四季赏花，漫步木质步道' },
  { id: 'NH-003', name: '香月花街', icon: '🏮', iconColor: '#e6a23c', shortDesc: '禅意商业街', location: '小镇核心区域', function: '禅意商业、文化体验', description: '长约800米，两侧禅意商铺，涵盖文创、非遗手作、特色餐饮。', openInfo: '9:30-21:00', highlights: '逛禅意商铺，品禅茶美食' },
  { id: 'NH-004', name: '拈花堂', icon: '🪷', iconColor: '#409eff', shortDesc: '禅坐抄经静心之所', location: '香月花街中段', function: '禅意体验、静心休憩', description: '中式禅堂建筑，提供禅坐、抄经、禅茶品鉴等禅意体验。', openInfo: '9:30-19:00', highlights: '禅坐冥想，抄经悟道' },
  { id: 'NH-005', name: '五灯湖', icon: '🌙', iconColor: '#409eff', shortDesc: '夜间灯光秀', location: '小镇南侧', function: '水景观赏、夜间演艺', description: '湖面5000㎡，每晚《禅行》灯光秀，19:00/20:00各一场。', openInfo: '9:00-21:30', highlights: '夜间灯光秀，湖光禅意' },
]

function showDetail(spot) {
  currentSpot.value = spot
  detailVisible.value = true
}
</script>

<style scoped>
.map-page {
  padding: 28px 32px;
  max-width: 1100px;
  margin: 0 auto;
}

.map-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.header-text h2 {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
}

.header-text p {
  color: var(--text-muted);
  font-size: 13px;
  margin-top: 4px;
}

.header-stats {
  display: flex;
  gap: 20px;
}

.stat-item {
  text-align: center;
}

.stat-num {
  display: block;
  font-size: 22px;
  font-weight: 700;
  color: var(--primary);
}

.stat-label {
  font-size: 12px;
  color: var(--text-muted);
}

/* Tab 切换 */
.area-tabs {
  display: flex;
  gap: 4px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 4px;
  margin-bottom: 20px;
  width: fit-content;
}

.tab-btn {
  padding: 8px 24px;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  background: transparent;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.tab-btn:hover {
  color: var(--text-primary);
}

.tab-btn.active {
  background: var(--primary);
  color: white;
  box-shadow: 0 2px 8px rgba(91, 106, 191, 0.3);
}

/* 景点网格 */
.spots-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 12px;
}

.spot-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
  background: var(--bg-card);
  border-radius: var(--radius);
  border: 1px solid var(--border);
  cursor: pointer;
  transition: all 0.25s;
}

.spot-card:hover {
  border-color: var(--primary-light);
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.spot-icon {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.spot-info {
  flex: 1;
  min-width: 0;
}

.spot-info h3 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 3px;
}

.spot-desc {
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.spot-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.meta-tag {
  font-size: 11px;
  padding: 1px 6px;
  background: var(--bg-page);
  border-radius: 4px;
  color: var(--primary);
  font-weight: 500;
}

.meta-open {
  font-size: 11px;
  color: var(--text-muted);
}

.spot-arrow {
  color: var(--text-muted);
  flex-shrink: 0;
  opacity: 0;
  transition: opacity 0.2s;
}

.spot-card:hover .spot-arrow {
  opacity: 1;
}

/* 详情弹窗 */
.spot-detail .detail-hero {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px;
  border-radius: var(--radius) var(--radius) 0 0;
  color: white;
  margin: -20px -24px 20px;
}

.detail-icon {
  font-size: 28px;
}

.detail-name {
  font-size: 18px;
  font-weight: 600;
}

.detail-body {
  padding: 0;
}

.detail-row {
  display: flex;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border);
}

.detail-label {
  width: 72px;
  color: var(--text-muted);
  font-size: 13px;
  flex-shrink: 0;
}

.detail-value {
  font-size: 13px;
  color: var(--text-primary);
}

.detail-section {
  margin-top: 16px;
}

.detail-section h4 {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 6px;
}

.detail-section p {
  font-size: 14px;
  line-height: 1.7;
  color: var(--text-secondary);
}
</style>
