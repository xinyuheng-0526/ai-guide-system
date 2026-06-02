<template>
  <div class="avatar-admin">
    <div class="avatar-layout">
      <!-- 左侧：预览 -->
      <div class="preview-section">
        <h3>实时预览</h3>
        <div class="preview-box">
          <DigitalAvatar
            :emotion="previewEmotion"
            :isSpeaking="false"
          />
        </div>
        <div class="emotion-grid">
          <button
            v-for="e in emotions"
            :key="e.value"
            class="emotion-btn"
            :class="{ active: previewEmotion === e.value }"
            @click="previewEmotion = e.value"
          >
            <span class="emotion-icon">{{ e.icon }}</span>
            <span class="emotion-label">{{ e.label }}</span>
          </button>
        </div>
      </div>

      <!-- 右侧：配置 -->
      <div class="config-section">
        <h3>数字人配置</h3>
        <el-form :model="config" label-width="100px" class="config-form">
          <el-form-item label="数字人名称">
            <el-input v-model="config.name" placeholder="请输入名称" />
          </el-form-item>

          <el-form-item label="形象风格">
            <div class="style-cards">
              <div
                v-for="style in styles"
                :key="style.id"
                class="style-card"
                :class="{ active: config.avatar_style === style.id }"
                @click="config.avatar_style = style.id"
              >
                <div class="style-name">{{ style.name }}</div>
                <div class="style-desc">{{ style.desc }}</div>
              </div>
            </div>
          </el-form-item>

          <el-form-item label="语音风格">
            <el-select v-model="config.voice_style" placeholder="选择语音" style="width: 100%">
              <el-option
                v-for="voice in voices"
                :key="voice.id"
                :label="voice.name"
                :value="voice.id"
              />
            </el-select>
          </el-form-item>

          <el-form-item label="自我介绍">
            <el-input
              v-model="config.description"
              type="textarea"
              :rows="4"
              placeholder="数字人的自我介绍..."
            />
          </el-form-item>

          <el-form-item>
            <button class="btn-save" @click="saveConfig" :disabled="saving">
              {{ saving ? '保存中...' : '保存配置' }}
            </button>
          </el-form-item>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { avatarApi } from '../../api'
import DigitalAvatar from '../../components/DigitalAvatar.vue'

const config = ref({
  name: '灵灵',
  avatar_style: 'default',
  voice_style: 'default',
  description: '',
})

const styles = ref([
  { id: 'default', name: '经典导游', desc: '亲切自然的导游形象' },
  { id: 'temple', name: '禅意法师', desc: '庄重典雅的禅修风格' },
  { id: 'modern', name: '现代顾问', desc: '时尚简约的科技风格' },
])

const voices = ref([
  { id: 'default', name: '灵灵-温柔' },
  { id: 'cheerful', name: '灵灵-活泼' },
  { id: 'calm', name: '灵灵-沉稳' },
  { id: 'caring', name: '灵灵-关心' },
])

const emotions = [
  { value: 'neutral', label: '中性', icon: '😌' },
  { value: 'positive', label: '开心', icon: '😊' },
  { value: 'curious', label: '好奇', icon: '🤔' },
  { value: 'negative', label: '关心', icon: '😔' },
]

const saving = ref(false)
const previewEmotion = ref('neutral')

async function loadConfig() {
  try {
    const { data } = await avatarApi.getConfig()
    Object.assign(config.value, data)
  } catch (err) {
    console.error('Load config error:', err)
  }
}

async function saveConfig() {
  saving.value = true
  try {
    await avatarApi.updateConfig(config.value)
    ElMessage.success('保存成功')
  } catch (err) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(loadConfig)
</script>

<style scoped>
.avatar-layout {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 24px;
}

.preview-section {
  background: var(--bg-card);
  border-radius: var(--radius);
  padding: 24px;
  border: 1px solid var(--border);
  text-align: center;
}

.preview-section h3 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}

.preview-box {
  background: linear-gradient(135deg, #f8f9ff 0%, #eef0ff 100%);
  border-radius: var(--radius-lg);
  padding: 24px;
  margin-bottom: 20px;
}

.emotion-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
}

.emotion-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 10px 4px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg-page);
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.emotion-btn:hover {
  border-color: var(--primary-light);
}

.emotion-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: white;
}

.emotion-icon {
  font-size: 16px;
  font-weight: 700;
}

.emotion-label {
  font-size: 11px;
  color: var(--text-muted);
}

.emotion-btn.active .emotion-label {
  color: rgba(255,255,255,0.8);
}

.config-section {
  background: var(--bg-card);
  border-radius: var(--radius);
  padding: 24px;
  border: 1px solid var(--border);
}

.config-section h3 {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
}

.style-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  width: 100%;
}

.style-card {
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.2s;
  text-align: center;
}

.style-card:hover {
  border-color: var(--primary-light);
}

.style-card.active {
  border-color: var(--primary);
  background: rgba(91, 106, 191, 0.06);
  box-shadow: 0 0 0 2px rgba(91, 106, 191, 0.15);
}

.style-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 2px;
}

.style-desc {
  font-size: 11px;
  color: var(--text-muted);
}

.btn-save {
  padding: 10px 28px;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.btn-save:hover {
  background: var(--primary-dark);
  box-shadow: 0 4px 12px rgba(91, 106, 191, 0.3);
}

.btn-save:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
