import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useChatStore = defineStore('chat', () => {
  const messages = ref([])
  const sessionId = ref('session_' + Date.now())
  const isLoading = ref(false)

  function addUserMessage(content, isVoice = false, audioUrl = null) {
    messages.value.push({ role: 'user', content, emotion: 'neutral', isVoice, audioUrl })
  }

  function addPhotoMessage(imageUrl, content = '') {
    messages.value.push({ role: 'user', content, emotion: 'neutral', isVoice: false, imageUrl })
  }

  function addAssistantMessage(content, emotion = 'neutral', sources = [], audioUrl = null) {
    messages.value.push({ role: 'assistant', content, emotion, sources, audioUrl })
  }

  function appendLastMessage(chunk) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.role === 'assistant') {
      last.content += chunk
    }
  }

  function setLastMessageMeta(emotion, sources) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.role === 'assistant') {
      if (emotion) last.emotion = emotion
      if (sources) last.sources = sources
    }
  }

  function setLastMessageAudio(audioUrl) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.role === 'assistant') {
      last.audioUrl = audioUrl
    }
  }

  function setLastMessageVideo(videoUrl) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.role === 'assistant') {
      last.videoUrl = videoUrl
    }
  }

  return { messages, sessionId, isLoading, addUserMessage, addPhotoMessage, addAssistantMessage, appendLastMessage, setLastMessageMeta, setLastMessageAudio, setLastMessageVideo }
})
