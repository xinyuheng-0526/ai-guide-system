<template>
  <div class="chat-page">
    <!-- 手机端：数字人折叠按钮 -->
    <button class="avatar-toggle" @click="avatarExpanded = !avatarExpanded">
      <span>{{ avatarExpanded ? '收起' : '👤 ' + avatarName }}</span>
    </button>

    <!-- 左侧：数字人区域 -->
    <div class="avatar-panel" :class="{ collapsed: !avatarExpanded }">
      <DigitalAvatar ref="avatarRef" :name="avatarName" @avatar-loaded="onAvatarLoaded" @avatar-error="onAvatarError" />

      <!-- 语言切换 -->
      <div class="lang-section">
        <p class="section-title">Language / 语言</p>
        <div class="lang-grid">
          <button
            v-for="lang in languages"
            :key="lang.id"
            class="lang-btn"
            :class="{ active: currentLang === lang.id }"
            @click="currentLang = lang.id"
          >
            {{ lang.label }}
          </button>
        </div>
      </div>

      <div class="quick-questions">
        <p class="section-title">常见问题</p>
        <div class="quick-grid">
          <button
            v-for="q in quickQuestions"
            :key="q"
            class="quick-btn"
            @click="sendQuickQuestion(q)"
          >
            {{ q }}
          </button>
        </div>
      </div>

      <!-- 手机扫码访问 -->
      <div class="qr-section">
        <p class="section-title">扫码手机访问</p>
        <img :src="qrUrl" alt="扫码访问" class="qr-img" />
        <p class="qr-hint">{{ currentUrl }}</p>
      </div>
    </div>

    <!-- 右侧：对话区域 -->
    <div class="chat-panel">
      <div class="messages-area" ref="messagesRef">
        <!-- 欢迎消息 -->
        <div v-if="messages.length === 0" class="welcome-area">
          <div class="welcome-icon">
            <span>{{ avatarName.charAt(0) }}</span>
          </div>
          <h3>您好，我是{{ avatarName }}</h3>
          <p>{{ avatarDescription }}，有什么可以帮您的？</p>
          <div class="welcome-suggestions">
            <button v-for="q in quickQuestions.slice(0, 3)" :key="q" class="suggest-chip" @click="sendQuickQuestion(q)">
              {{ q }}
            </button>
          </div>
        </div>

        <div
          v-for="(msg, index) in messages"
          :key="index"
          class="message-row"
          :class="msg.role"
        >
          <div class="message-avatar" v-if="msg.role === 'assistant'">
            <span class="avatar-ling">{{ avatarName.charAt(0) }}</span>
          </div>
          
          <!-- 用户消息：只显示语音气泡 -->
          <div v-if="msg.role === 'user' && msg.isVoice" class="message-bubble voice-bubble user">
            <div class="voice-content">
              <button class="voice-play-btn" :class="{ playing: msg.audioUrl === currentPlayingAudio }" @click="toggleAudioPlay(msg)">
                <svg v-if="msg.audioUrl !== currentPlayingAudio" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                <svg v-else viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>
              </button>
              <div class="voice-wave">
                <span v-for="n in 8" :key="n" :style="{ height: (Math.random() * 16 + 8) + 'px', animationDelay: (n * 0.1) + 's' }"></span>
              </div>
              <span class="voice-duration">{{ msg.audioDuration || '1' }}"</span>
            </div>
          </div>
          
          <!-- 用户照片消息 -->
          <div v-else-if="msg.role === 'user' && msg.imageUrl" class="message-bubble user photo-bubble">
            <img :src="msg.imageUrl" class="photo-msg-img" />
            <div class="message-text" v-if="msg.content">{{ msg.content }}</div>
          </div>

          <!-- 用户文字消息 -->
          <div v-else-if="msg.role === 'user' && !msg.isVoice" class="message-bubble user">
            <div class="message-text">{{ msg.content }}</div>
          </div>
          
          <!-- AI回复：只显示文字，数字人自动说话 -->
          <div v-else-if="msg.role === 'assistant'" class="message-bubble assistant" :class="{ loading: !msg.content && isLoading }">
            <!-- 文字内容 -->
            <div v-if="msg.content" class="message-text" v-html="formatMessage(msg.content)"></div>
            <!-- 加载动画 -->
            <div v-else-if="isLoading" class="typing-dots">
              <span></span><span></span><span></span>
            </div>
            <!-- 来源信息 -->
            <div v-if="msg.sources && msg.sources.length" class="message-sources">
              <span class="source-label">来源：</span>
              <span v-for="s in msg.sources" :key="s" class="source-tag">{{ s }}</span>
            </div>
          </div>
          
          <div class="message-avatar" v-if="msg.role === 'user'">
            <span class="avatar-user">你</span>
          </div>
        </div>
      </div>

      <!-- 关联话题（AI回答后显示） -->
      <div v-if="followUps.length" class="follow-ups">
        <button v-for="q in followUps" :key="q" class="follow-up-btn" @click="sendQuickQuestion(q)">
          {{ q }}
        </button>
      </div>

      <!-- 兴趣偏好 + 输入区域 -->
      <div class="input-area">
        <div class="interest-bar">
          <button
            v-for="interest in interests"
            :key="interest.id"
            class="interest-chip"
            :class="{ active: selectedInterest === interest.id }"
            @click="selectInterest(interest.id)"
          >
            {{ interest.icon }} {{ interest.label }}
          </button>
        </div>
        <div class="input-wrapper">
          <input
            v-model="inputText"
            class="chat-input"
            placeholder="请输入您的问题..."
            @keyup.enter="sendMessage"
            :disabled="isLoading"
          />
          <div class="input-actions">
            <button class="action-btn location-btn" @click="getLocation" :disabled="isLoading" title="定位附近景点">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
            </button>
            <button class="action-btn camera-btn" @click="openCamera" :disabled="isLoading" title="拍照识景">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
            </button>
            <button class="action-btn voice-btn" :class="{ recording: isRecording }" @click="toggleVoice">
              <svg v-if="!isRecording" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
              <svg v-else viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>
            </button>
            <button class="action-btn send-btn" :disabled="!inputText.trim() || isLoading" @click="sendMessage">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
            </button>
          </div>
        </div>
      </div>

    </div>

    <!-- 摄像头预览 -->
    <div v-if="cameraActive" class="camera-overlay">
      <div class="camera-preview">
        <video ref="cameraVideo" autoplay playsinline class="camera-video"></video>
        <div class="camera-actions">
          <button class="camera-capture" @click="capturePhoto">
            <svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="white" stroke-width="2"><circle cx="12" cy="12" r="10"/></svg>
          </button>
          <button class="camera-close" @click="closeCamera">取消</button>
        </div>
      </div>
    </div>
    <canvas ref="captureCanvas" style="display:none"></canvas>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted } from 'vue'
import { useChatStore } from '../../stores/chat'
import { avatarApi } from '../../api'
import DigitalAvatar from '../../components/DigitalAvatar.vue'

const store = useChatStore()
const messages = computed(() => store.messages)
const isLoading = computed(() => store.isLoading)

const inputText = ref('')
const isRecording = ref(false)
const isSpeaking = ref(false)
const currentEmotion = ref('neutral')
const messagesRef = ref(null)
const avatarRef = ref(null)
const currentPlayingAudio = ref(null)
const cameraActive = ref(false)
const cameraVideo = ref(null)
const captureCanvas = ref(null)
const avatarExpanded = ref(false)  // 手机端默认折叠
const followUps = ref([])  // 关联话题
let cameraStream = null

// 数字人配置
const avatarName = ref('灵灵')
const avatarDescription = ref('灵山胜境 AI 智能导游')

// 多语言
const currentLang = ref('zh')
const currentUrl = window.location.href
const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=120x120&data=${encodeURIComponent(window.location.href)}`
const languages = [
  { id: 'zh', label: '中文' },
  { id: 'en', label: 'English' },
  { id: 'ja', label: '日本語' },
]

// 加载数字人配置
async function loadAvatarConfig() {
  try {
    const { data } = await avatarApi.getConfig()
    avatarName.value = data.name || '灵灵'
    avatarDescription.value = data.description || '灵山胜境 AI 智能导游'
  } catch (err) {
    console.error('Load avatar config error:', err)
  }
}

onMounted(loadAvatarConfig)

// 情绪 → 数字人表情映射
const moodMap = {
  positive: 'happy',
  negative: 'concerned',
  neutral: 'neutral',
  curious: 'surprised',
  confused: 'concerned',
  excited: 'excited',
}

// 待播放的音频队列（按句子）
const pendingAudios = []
let playingAudios = false
let requestId = 0  // 请求版本号，新请求让旧请求的音频失效

// 全局音频上下文
let audioContext = null
let currentAudioSource = null

function getAudioContext() {
  if (!audioContext) {
    audioContext = new (window.AudioContext || window.webkitAudioContext)()
  }
  return audioContext
}

async function toggleAudioPlay(msg) {
  if (msg.audioUrl === currentPlayingAudio.value) {
    // 停止播放
    if (currentAudioSource) {
      currentAudioSource.stop()
      currentAudioSource = null
    }
    currentPlayingAudio.value = null
    return
  }

  // 停止之前的播放
  if (currentAudioSource) {
    currentAudioSource.stop()
    currentAudioSource = null
  }

  try {
    const ctx = getAudioContext()
    if (ctx.state === 'suspended') await ctx.resume()

    const resp = await fetch(msg.audioUrl)
    const buf = await resp.arrayBuffer()
    const audioBuffer = await ctx.decodeAudioData(buf)

    currentAudioSource = ctx.createBufferSource()
    currentAudioSource.buffer = audioBuffer
    currentAudioSource.connect(ctx.destination)
    currentAudioSource.onended = () => {
      currentPlayingAudio.value = null
      currentAudioSource = null
    }

    currentPlayingAudio.value = msg.audioUrl
    currentAudioSource.start()
  } catch (err) {
    console.error('Audio play error:', err)
    currentPlayingAudio.value = null
  }
}

function onAvatarLoaded() {
  console.log('[Chat] 3D avatar ready')
}

function onAvatarError(msg) {
  console.warn('[Chat] Avatar load error:', msg)
}

// 兴趣偏好
const interests = [
  { id: 'history', label: '历史文化', icon: '📜' },
  { id: 'nature', label: '自然风光', icon: '🌿' },
  { id: 'religion', label: '佛教文化', icon: '🙏' },
  { id: 'photography', label: '拍照打卡', icon: '📸' },
]
const selectedInterest = ref(null)

function selectInterest(interestId) {
  selectedInterest.value = selectedInterest.value === interestId ? null : interestId
}

function getInterestLabel(interestId) {
  const interest = interests.find(i => i.id === interestId)
  return interest ? interest.label : ''
}

// 根据兴趣获取个性化问候
function getInterestGreeting() {
  if (!selectedInterest.value) return ''
  const greetings = {
    history: '我看到您对历史文化感兴趣，我会重点为您介绍景点的历史背景和文化内涵。',
    nature: '我看到您喜欢自然风光，我会为您推荐最美的观景点和自然景观。',
    religion: '我看到您对佛教文化感兴趣，我会为您详细讲解佛教典故和禅意体验。',
    photography: '我看到您喜欢拍照打卡，我会为您推荐最佳拍照点和时间。',
  }
  return greetings[selectedInterest.value] || ''
}

const quickQuestions = [
  '灵山大佛有多高？',
  '九龙灌浴几点表演？',
  '推荐游览路线',
  '门票多少钱？',
  '梵宫有什么好看的？',
]

function formatMessage(text) {
  return text.replace(/\n/g, '<br/>')
}

async function scrollToBottom() {
  await nextTick()
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}

// 按顺序驱动 avatar 说话（带请求版本号检查）
async function playPendingAudios(reqId) {
  if (playingAudios) return
  playingAudios = true
  while (pendingAudios.length > 0) {
    // 新请求已启动，停止旧的播放
    if (reqId !== requestId) {
      console.log('[playPendingAudios] Stale request, aborting')
      break
    }
    const { audio_url, text } = pendingAudios.shift()
    if (avatarRef.value && audio_url && text) {
      try {
        await avatarRef.value.speakWithAudio(audio_url, text)
      } catch (err) {
        console.error('[playPendingAudios] error:', err)
      }
    }
  }
  playingAudios = false
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || isLoading.value) return

  store.addUserMessage(text)
  inputText.value = ''
  followUps.value = []
  store.isLoading = true
  isSpeaking.value = true

  // 停止上一轮的语音，重置队列
  requestId++
  const reqId = requestId
  if (avatarRef.value) avatarRef.value.stopSpeaking()
  pendingAudios.length = 0
  playingAudios = false

  // 先插入一个空的助手消息，用于流式填充
  store.addAssistantMessage('', 'neutral', [])
  await scrollToBottom()

  let reader = null
  const controller = new AbortController()

  // 30秒超时保护，防止卡死
  const timeout = setTimeout(() => {
    controller.abort()
  }, 30000)

  let gotResponse = false

  try {
    const resp = await fetch('/api/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        session_id: store.sessionId,
        voice_output: true,
        video_output: false,
        user_interest: selectedInterest.value,
        language: currentLang.value,
      }),
      signal: controller.signal,
    })

    if (!resp.ok) throw new Error('Network error: ' + resp.status)

    reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    let streamDone = false
    while (!streamDone) {
      let readResult
      try {
        readResult = await reader.read()
      } catch (e) {
        // 流关闭时 reader.read() 可能抛错，如果已收到内容则视为正常结束
        if (gotResponse) break
        throw e
      }
      const { done, value } = readResult
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const data = JSON.parse(line.slice(6))

        if (data.type === 'meta') {
          currentEmotion.value = data.emotion || 'neutral'
          store.setLastMessageMeta(data.emotion, data.sources)
          const mood = moodMap[data.emotion] || 'neutral'
          if (avatarRef.value) avatarRef.value.setMood(mood)
        } else if (data.type === 'chunk') {
          gotResponse = true
          store.appendLastMessage(data.content)
          await scrollToBottom()
        } else if (data.type === 'audio') {
          console.log('[SSE] Audio event received:', data)
          pendingAudios.push(data)
          playPendingAudios(reqId)
        } else if (data.type === 'done') {
          streamDone = true
          break
        }
      }
    }
  } catch (err) {
    if (err.name === 'AbortError') {
      console.warn('[Chat] Request timed out or cancelled')
    } else {
      console.error('Chat error:', err)
    }
    // 只有在没有收到任何回复时才显示错误
    if (!gotResponse) {
      store.setLastMessageMeta('negative', [])
      store.appendLastMessage('抱歉，暂时无法连接到服务器。请稍后再试。')
    }
  } finally {
    clearTimeout(timeout)
    if (reader) {
      try { reader.cancel() } catch (e) {}
    }
    store.isLoading = false
    isSpeaking.value = false
    generateFollowUps()
    await scrollToBottom()
  }
}

// 生成关联话题
function generateFollowUps() {
  const last = store.messages[store.messages.length - 1]
  if (!last || last.role !== 'assistant' || !last.content) { followUps.value = []; return }
  const text = last.content

  const topicMap = [
    { keywords: ['大佛', '佛像', '88米', '青铜'], questions: ['灵山大佛怎么上去？', '大佛脚下有什么？', '灵山大佛门票多少钱？'] },
    { keywords: ['九龙灌浴', '喷泉', '表演'], questions: ['九龙灌浴几点表演？', '表演持续多久？', '附近还有什么景点？'] },
    { keywords: ['梵宫', '宫殿', '吉祥颂'], questions: ['梵宫里面有什么？', '吉祥颂演出时间？', '梵宫要额外买票吗？'] },
    { keywords: ['拈花湾', '小镇', '禅意'], questions: ['拈花湾晚上有什么活动？', '拈花湾美食推荐', '拈花湾住宿推荐'] },
    { keywords: ['路线', '推荐', '游览'], questions: ['半天怎么安排？', '带老人推荐路线', '亲子游路线推荐'] },
    { keywords: ['门票', '价格', '多少钱'], questions: ['有没有优惠票？', '包含哪些景点？', '需要提前预约吗？'] },
    { keywords: ['吃', '餐', '素斋', '美食'], questions: ['素斋在哪里吃？', '附近有什么餐厅？', '推荐特色小吃'] },
    { keywords: ['历史', '文化', '佛教', '典故'], questions: ['灵山大佛的由来？', '佛教文化体验项目', '祥符禅寺历史'] },
    { keywords: ['拍照', '打卡', '摄影'], questions: ['最佳拍照点在哪？', '什么时候光线最好？', '夜景好看吗？'] },
    { keywords: ['休息', '累', '坐', '歇'], questions: ['哪里有休息区？', '有空调的地方吗？', '最近的卫生间在哪？'] },
  ]

  const matched = []
  for (const t of topicMap) {
    if (t.keywords.some(k => text.includes(k))) {
      matched.push(...t.questions)
    }
  }

  // 去重，最多显示3个
  followUps.value = [...new Set(matched)].slice(0, 3)
}

// ── 拍照识景 ──
async function openCamera() {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment', width: 1280, height: 720 }
    })
    cameraActive.value = true
    await nextTick()
    if (cameraVideo.value) {
      cameraVideo.value.srcObject = cameraStream
    }
  } catch (err) {
    console.error('Camera error:', err)
    store.addAssistantMessage('无法访问摄像头，请检查浏览器权限设置。', 'negative')
  }
}

function closeCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach(t => t.stop())
    cameraStream = null
  }
  cameraActive.value = false
}

async function capturePhoto() {
  if (!cameraVideo.value || !captureCanvas.value) return

  const video = cameraVideo.value
  const canvas = captureCanvas.value

  // 压缩图片到最大 800px 宽
  const maxW = 800
  const scale = Math.min(1, maxW / video.videoWidth)
  canvas.width = Math.round(video.videoWidth * scale)
  canvas.height = Math.round(video.videoHeight * scale)
  canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)

  closeCamera()

  // 转为 blob（压缩质量 0.7）
  const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.7))
  if (!blob) return

  // 显示用户照片消息
  const imageUrl = URL.createObjectURL(blob)
  store.addPhotoMessage(imageUrl, '📷 拍照识景')
  store.addAssistantMessage('', 'neutral', [])
  store.isLoading = true
  await scrollToBottom()

  try {
    const form = new FormData()
    form.append('image', blob, 'photo.jpg')
    form.append('language', currentLang.value)

    const resp = await fetch('/api/recognize/photo', { method: 'POST', body: form })
    const data = await resp.json()

    if (data.success) {
      store.setLastMessageMeta('positive', data.sources || [])
      // 流式显示回复
      const text = data.answer || ''
      for (let i = 0; i < text.length; i += 5) {
        store.appendLastMessage(text.slice(i, i + 5))
        await scrollToBottom()
        await new Promise(r => setTimeout(r, 20))
      }
      generateFollowUps()

      // 生成语音并播报
      if (text) {
        try {
          const ttsForm = new FormData()
          ttsForm.append('text', text)
          ttsForm.append('language', currentLang.value)
          const ttsResp = await fetch('/api/recognize/tts', { method: 'POST', body: ttsForm })
          const ttsData = await ttsResp.json()
          if (ttsData.success && ttsData.audio_url && avatarRef.value) {
            const mood = moodMap['positive'] || 'neutral'
            avatarRef.value.setMood(mood)
            await avatarRef.value.speakWithAudio(ttsData.audio_url, text)
          }
        } catch (e) {
          console.error('TTS error:', e)
        }
      }
    } else {
      store.setLastMessageMeta('negative', [])
      store.appendLastMessage(data.message || '未能识别出景点，请对准景点重试。')
    }
  } catch (err) {
    console.error('Recognize error:', err)
    store.setLastMessageMeta('negative', [])
    store.appendLastMessage('识别服务暂时不可用，请稍后再试。')
  } finally {
    store.isLoading = false
    await scrollToBottom()
  }
}

// ── GPS定位 ──
async function getLocation() {
  if (!navigator.geolocation) {
    store.addAssistantMessage('您的浏览器不支持定位功能。', 'negative')
    return
  }

  store.addUserMessage('📍 定位附近景点')
  store.addAssistantMessage('', 'neutral', [])
  store.isLoading = true
  await scrollToBottom()

  navigator.geolocation.getCurrentPosition(
    async (pos) => {
      try {
        const resp = await fetch('/api/location/nearby', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            latitude: pos.coords.latitude,
            longitude: pos.coords.longitude,
            language: currentLang.value,
          }),
        })
        const data = await resp.json()
        if (data.success) {
          store.setLastMessageMeta('positive', [])
          // 组合：定位信息 + AI讲解
          let msg = data.message
          if (data.intro) {
            msg += '\n\n' + data.intro
          }
          msg += '\n\n💡 想去哪里？告诉我景点名称，我为您规划路线！'
          store.appendLastMessage(msg)
        } else {
          store.setLastMessageMeta('negative', [])
          store.appendLastMessage(data.message || '定位失败')
        }
      } catch (err) {
        store.setLastMessageMeta('negative', [])
        store.appendLastMessage('定位服务暂时不可用。')
      } finally {
        store.isLoading = false
        await scrollToBottom()
      }
    },
    async (err) => {
      // GPS 不可用时，提供手动选择
      store.setLastMessageMeta('confused', [])
      store.appendLastMessage('无法获取GPS位置。您当前在哪个景点附近？可以告诉我景点名称，我来为您讲解。')
      store.isLoading = false
      await scrollToBottom()
    },
    { enableHighAccuracy: true, timeout: 10000 }
  )
}

function sendQuickQuestion(q) {
  inputText.value = q
  sendMessage()
}

let mediaRecorder = null
let audioChunks = []

async function toggleVoice() {
  if (isRecording.value) {
    // 停止录音
    isRecording.value = false
    if (mediaRecorder && mediaRecorder.state === 'recording') {
      mediaRecorder.stop()
    }
    return
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=opus' })
    audioChunks = []

    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) audioChunks.push(e.data)
    }

    mediaRecorder.onstop = async () => {
      // 停止麦克风
      stream.getTracks().forEach(t => t.stop())

      const blob = new Blob(audioChunks, { type: 'audio/webm' })
      await sendVoiceAudio(blob)
    }

    mediaRecorder.start()
    isRecording.value = true
  } catch (err) {
    console.error('Microphone error:', err)
    store.addAssistantMessage('无法访问麦克风，请检查浏览器权限设置。', 'negative')
  }
}

async function sendVoiceAudio(blob) {
  if (isLoading.value) return

  // 停止上一轮的语音，重置队列
  requestId++
  const reqId = requestId
  if (avatarRef.value) avatarRef.value.stopSpeaking()
  pendingAudios.length = 0
  playingAudios = false

  // 立即显示用户语音气泡，提供即时反馈
  const audioBlobUrl = URL.createObjectURL(blob)
  store.addUserMessage('[正在识别...]', true, audioBlobUrl)
  await scrollToBottom()

  // 立即插入空的助手消息，显示加载动画
  store.addAssistantMessage('', 'neutral', [])
  store.isLoading = true
  await scrollToBottom()

  let reader = null
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 60000)

  try {
    const form = new FormData()
    form.append('audio', blob, 'recording.webm')
    form.append('session_id', store.sessionId)
    form.append('language', currentLang.value)
    if (selectedInterest.value) {
      form.append('user_interest', selectedInterest.value)
    }

    // 使用流式接口
    const resp = await fetch('/api/chat/voice-stream', { method: 'POST', body: form, signal: controller.signal })
    if (!resp.ok) throw new Error('Voice API error: ' + resp.status)

    reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    let streamDone = false
    while (!streamDone) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const data = JSON.parse(line.slice(6))

        if (data.type === 'meta') {
          // 更新用户语音消息为识别的文字
          const userMessages = store.messages.filter(m => m.role === 'user')
          if (userMessages.length > 0 && data.recognized_text) {
            const lastUserMsg = userMessages[userMessages.length - 1]
            lastUserMsg.content = data.recognized_text
          }
          // 设置助手消息元数据
          store.setLastMessageMeta(data.emotion || 'neutral', data.sources || [])
          const mood = moodMap[data.emotion] || 'neutral'
          if (avatarRef.value) avatarRef.value.setMood(mood)
        } else if (data.type === 'chunk') {
          store.appendLastMessage(data.content)
          await scrollToBottom()
        } else if (data.type === 'audio') {
          console.log('[VoiceStream] Audio received:', data.audio_url)
          pendingAudios.push(data)
          playPendingAudios(reqId)
        } else if (data.type === 'done') {
          streamDone = true
          break
        }
      }
    }
  } catch (err) {
    console.error('Voice error:', err)
    store.setLastMessageMeta('negative', [])
    store.appendLastMessage('语音识别失败，请重试。')
  } finally {
    clearTimeout(timeout)
    if (reader) try { reader.cancel() } catch (e) {}
    store.isLoading = false
    await scrollToBottom()
  }
}
</script>

<style scoped>
.chat-page {
  display: flex;
  height: 100%;
  background: var(--bg-page);
}

/* 左侧数字人面板 */
.avatar-panel {
  width: 280px;
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px 14px 20px;
  background: linear-gradient(180deg, #f8f9ff 0%, var(--bg-card) 40%, var(--bg-card) 100%);
  box-shadow: var(--shadow);
  overflow-y: auto;
  overflow-x: hidden;
  flex-shrink: 0;
}

.avatar-panel::-webkit-scrollbar {
  width: 4px;
}

.avatar-panel::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 4px;
}

.quick-questions {
  margin-top: 14px;
  width: 100%;
  flex-shrink: 0;
}

/* 语言切换 */
.lang-section {
  margin-top: 10px;
  width: 100%;
  flex-shrink: 0;
}

.lang-grid {
  display: flex;
  gap: 4px;
}

.lang-btn {
  flex: 1;
  padding: 6px 4px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.2s;
  font-size: 11px;
  font-weight: 500;
  color: var(--text-secondary);
  font-family: inherit;
}

.lang-btn:hover {
  border-color: var(--primary-light);
  color: var(--primary);
}

.lang-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: white;
  box-shadow: 0 2px 6px rgba(91, 106, 191, 0.3);
}

/* 兴趣选择 */
.interest-section {
  margin-top: 14px;
  width: 100%;
  flex-shrink: 0;
}

.section-title {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 10px;
  text-align: center;
  text-transform: uppercase;
  letter-spacing: 1px;
  font-weight: 600;
}

.interest-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}

.interest-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 10px 6px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.25s;
  font-family: inherit;
}

.interest-btn:hover {
  border-color: var(--primary-light);
  background: rgba(91, 106, 191, 0.05);
}

.interest-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: white;
}

.interest-icon {
  font-size: 20px;
}

.interest-label {
  font-size: 11px;
  color: var(--text-secondary);
}

.interest-btn.active .interest-label {
  color: white;
}

.interest-hint {
  font-size: 11px;
  color: var(--primary);
  text-align: center;
  margin-top: 8px;
}

.quick-title {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 10px;
  text-align: center;
  text-transform: uppercase;
  letter-spacing: 1px;
  font-weight: 600;
}

.quick-grid {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.quick-btn {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 8px 12px;
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.25s;
  text-align: left;
  font-family: inherit;
}

.quick-btn:hover {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
  box-shadow: 0 2px 8px rgba(91, 106, 191, 0.3);
}

/* 右侧对话面板 */
.chat-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.messages-area {
  flex: 1;
  overflow-y: auto;
  padding: 24px 28px;
  scroll-behavior: smooth;
  background:
    radial-gradient(ellipse at 20% 0%, rgba(91, 106, 191, 0.03) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 100%, rgba(124, 138, 219, 0.03) 0%, transparent 50%);
}

/* 欢迎区域 */
.welcome-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--text-secondary);
  text-align: center;
  padding: 40px;
}

.welcome-icon {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
  box-shadow: 0 8px 24px rgba(91, 106, 191, 0.25);
}

.welcome-icon span {
  color: white;
  font-size: 28px;
  font-weight: 800;
}

.welcome-area h3 {
  font-size: 20px;
  color: var(--text-primary);
  margin-bottom: 6px;
}

.welcome-area p {
  font-size: 14px;
  color: var(--text-muted);
  margin-bottom: 24px;
}

.welcome-suggestions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: center;
}

.suggest-chip {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 8px 16px;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
}

.suggest-chip:hover {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}

/* 消息气泡 */
.message-row {
  display: flex;
  align-items: flex-start;
  margin-bottom: 20px;
  gap: 10px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.message-row.user {
  display: flex;
  justify-content: flex-end;
}

.message-avatar {
  flex-shrink: 0;
}

.avatar-ling {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  color: white;
  font-size: 14px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(91, 106, 191, 0.2);
}

.avatar-user {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: linear-gradient(135deg, #f59e0b, #ef4444);
  color: white;
  font-size: 14px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.2);
}

.message-bubble {
  max-width: 68%;
  padding: 14px 18px;
  border-radius: var(--radius);
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}

.message-bubble.assistant {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 4px var(--radius) var(--radius) var(--radius);
  box-shadow: var(--shadow);
  color: var(--text-primary);
}

.message-bubble.user {
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
  color: white;
  border-radius: var(--radius) 4px var(--radius) var(--radius);
  box-shadow: 0 4px 12px rgba(91, 106, 191, 0.25);
}

.message-sources {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.source-label {
  font-size: 11px;
  color: var(--text-muted);
}

.source-tag {
  font-size: 11px;
  padding: 2px 8px;
  background: var(--bg-page);
  border-radius: 4px;
  color: var(--text-secondary);
}

/* 语音气泡样式 */
.message-bubble.voice-bubble {
  min-width: 120px;
  max-width: 220px;
  padding: 0;
}

.voice-content {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
}

.voice-play-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 255, 255, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
  color: rgba(255, 255, 255, 0.9);
  transition: all 0.2s;
}

.message-bubble.user .voice-play-btn {
  background: rgba(255, 255, 255, 0.2);
}

.message-bubble.assistant .voice-play-btn {
  background: rgba(91, 106, 191, 0.15);
  color: var(--primary);
}

.voice-play-btn:hover {
  transform: scale(1.1);
}

.voice-play-btn.playing {
  background: rgba(91, 106, 191, 0.3) !important;
}

.voice-wave {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 3px;
  height: 20px;
}

.voice-wave span {
  width: 3px;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 2px;
  animation: voiceWave 0.8s infinite ease-in-out;
}

.message-bubble.assistant .voice-wave span {
  background: rgba(91, 106, 191, 0.5);
}

.message-bubble.user .voice-wave span {
  background: rgba(255, 255, 255, 0.6);
}

.message-bubble.user .voice-play-btn.playing + .voice-wave span {
  background: rgba(255, 255, 255, 0.9);
}

.message-bubble.assistant .voice-play-btn.playing + .voice-wave span {
  background: var(--primary);
}

@keyframes voiceWave {
  0%, 100% { opacity: 0.4; }
  50% { opacity: 1; }
}

.voice-duration {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
  flex-shrink: 0;
}

.message-bubble.assistant .voice-duration {
  color: var(--text-muted);
}

.message-bubble.user .voice-duration {
  color: rgba(255, 255, 255, 0.6);
}

/* AI回复语音迷你按钮 */
.voice-mini {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

.voice-mini-btn {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: none;
  background: rgba(91, 106, 191, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--primary);
  transition: all 0.2s;
}

.voice-mini-btn:hover {
  background: rgba(91, 106, 191, 0.2);
  transform: scale(1.1);
}

.voice-mini-btn.playing {
  background: rgba(91, 106, 191, 0.3);
}

.voice-mini-text {
  font-size: 12px;
  color: var(--text-muted);
}

/* 加载动画 */
.message-bubble.loading {
  padding: 16px 24px;
}

.typing-dots {
  display: flex;
  gap: 5px;
  align-items: center;
}

.typing-dots span {
  width: 7px;
  height: 7px;
  background: var(--primary-light);
  border-radius: 50%;
  animation: bounce 1.2s infinite;
}

.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }

@keyframes bounce {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
  30% { transform: translateY(-8px); opacity: 1; }
}

/* 输入区域 */
.input-area {
  padding: 16px 24px 20px;
  background: var(--bg-card);
  border-top: 1px solid var(--border);
}

.input-wrapper {
  display: flex;
  align-items: center;
  background: var(--bg-page);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 4px 6px 4px 18px;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input-wrapper:focus-within {
  border-color: var(--primary-light);
  box-shadow: 0 0 0 3px rgba(91, 106, 191, 0.1);
}

.chat-input {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 14px;
  color: var(--text-primary);
  padding: 10px 0;
  outline: none;
  font-family: inherit;
}

.chat-input::placeholder {
  color: var(--text-muted);
}

.input-actions {
  display: flex;
  gap: 4px;
  align-items: center;
}

.action-btn {
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;
  color: var(--text-muted);
  background: transparent;
}

.action-btn:hover {
  background: var(--border);
  color: var(--text-primary);
}

.send-btn {
  background: var(--primary) !important;
  color: white !important;
  box-shadow: 0 2px 8px rgba(91, 106, 191, 0.3);
}

.send-btn:hover {
  background: var(--primary-dark) !important;
  transform: scale(1.05);
}

.send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  transform: none;
}

.voice-btn.recording {
  background: #fef2f2 !important;
  color: #ef4444 !important;
  animation: pulse-rec 1s infinite;
}

@keyframes pulse-rec {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.3); }
  50% { box-shadow: 0 0 0 6px rgba(239, 68, 68, 0); }
}

/* 定位 */
.location-btn:hover {
  background: #dcfce7 !important;
  color: #16a34a !important;
}

/* 兴趣偏好条 */
.interest-bar {
  display: flex;
  gap: 6px;
  overflow-x: auto;
  padding-bottom: 6px;
  margin-bottom: 4px;
  -webkit-overflow-scrolling: touch;
}

.interest-bar::-webkit-scrollbar { display: none; }

.interest-chip {
  flex-shrink: 0;
  padding: 4px 10px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--bg-card);
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
  white-space: nowrap;
}

.interest-chip:hover { border-color: var(--primary-light); color: var(--primary); }

.interest-chip.active {
  background: var(--primary);
  border-color: var(--primary);
  color: white;
}

/* 关联话题 */
.follow-ups {
  display: flex;
  gap: 6px;
  padding: 6px 12px;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.follow-ups::-webkit-scrollbar { display: none; }

.follow-up-btn {
  flex-shrink: 0;
  padding: 6px 14px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--bg-card);
  font-size: 12px;
  color: var(--primary);
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
  white-space: nowrap;
}

.follow-up-btn:hover {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}

/* 照片消息 */
.photo-bubble {
  padding: 6px !important;
  max-width: 240px !important;
}

.photo-msg-img {
  width: 100%;
  border-radius: 8px;
  display: block;
  margin-bottom: 4px;
}

.photo-bubble .message-text {
  font-size: 12px;
  text-align: center;
  padding: 2px 0;
}

/* 拍照识景 */
.camera-btn:hover {
  background: #e0f2fe !important;
  color: #0284c7 !important;
}

.camera-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.85);
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
}

.camera-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
}

.camera-video {
  max-width: 90vw;
  max-height: 70vh;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.4);
}

.camera-actions {
  display: flex;
  gap: 20px;
  align-items: center;
}

.camera-capture {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  border: 4px solid white;
  background: rgba(255,255,255,0.2);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.camera-capture:hover {
  background: rgba(255,255,255,0.4);
  transform: scale(1.1);
}

.camera-close {
  padding: 10px 24px;
  border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.3);
  background: transparent;
  color: white;
  font-size: 14px;
  cursor: pointer;
  font-family: inherit;
}

.camera-close:hover {
  background: rgba(255,255,255,0.1);
}

/* 二维码 */
.qr-section {
  margin-top: 14px;
  width: 100%;
  flex-shrink: 0;
  text-align: center;
}

.qr-img {
  width: 100px;
  height: 100px;
  border-radius: 8px;
  border: 1px solid var(--border);
  margin: 6px auto;
}

.qr-hint {
  font-size: 10px;
  color: var(--text-muted);
  word-break: break-all;
  padding: 0 8px;
}

/* 手机端：折叠按钮（桌面隐藏） */
.avatar-toggle { display: none; }

/* 手机端适配 */
@media (max-width: 768px) {
  .avatar-toggle { display: none; } /* 不需要折叠了 */

  .chat-page { flex-direction: column; height: 100%; overflow: hidden; }

  .avatar-panel {
    width: 100%;
    flex: none;
    flex-direction: row;
    align-items: center;
    justify-content: center;
    padding: 6px 10px;
    gap: 12px;
    border-right: none;
    border-bottom: 1px solid var(--border);
    overflow: hidden;
    height: 28vh;
    min-height: 130px;
    max-height: 200px;
    background: linear-gradient(180deg, #f8f9ff, var(--bg-card));
  }

  .avatar-wrap { padding: 0; transform: scale(0.55); transform-origin: center center; margin: -55px 0; }
  .avatar-stage { border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
  .status-bar { font-size: 12px; margin-top: 4px; }

  .quick-questions, .qr-section { display: none; }
  .interest-chip { padding: 3px 8px; font-size: 11px; }
  .follow-up-btn { padding: 4px 10px; font-size: 11px; }

  .lang-section { margin: 0; flex: 1; }
  .lang-grid { flex-direction: column; gap: 4px; }
  .lang-btn { padding: 5px 8px; font-size: 10px; }

  .chat-panel { flex: 1; min-height: 0; display: flex; flex-direction: column; }
  .messages-area { padding: 6px 8px; flex: 1; overflow-y: auto; }
  .input-area { flex: none; padding: 6px 8px 10px; }
  .chat-input { font-size: 16px; }
  .action-btn { width: 32px; height: 32px; }
  .input-wrapper { padding: 2px 4px 2px 10px; }

  /* 消息气泡缩小 */
  .message-bubble { max-width: 78%; padding: 8px 12px; font-size: 13px; }
  .message-avatar .avatar-ling, .avatar-user { width: 24px; height: 24px; font-size: 10px; border-radius: 6px; }
  .welcome-icon { width: 40px; height: 40px; border-radius: 12px; }
  .welcome-icon span { font-size: 18px; }
  .welcome-area h3 { font-size: 15px; }
  .welcome-area p { font-size: 12px; }
  .suggest-chip { padding: 5px 10px; font-size: 11px; }
}
</style>
