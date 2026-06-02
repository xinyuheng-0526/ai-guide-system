<template>
  <div class="avatar-wrap">
    <div class="avatar-stage">
      <canvas ref="canvasRef" class="avatar-canvas" />
      <div v-if="loading" class="loading-overlay">
        <div class="spinner"></div>
        <span>加载数字人中...</span>
      </div>
    </div>
    <div class="status-bar">
      <span v-if="isSpeaking" class="status-speaking">
        <span class="wave"><i v-for="n in 4" :key="n"></i></span>
        正在为您讲解...
      </span>
      <span v-else class="status-idle">
        <span class="dot"></span>
        {{ name }} · AI 导游
      </span>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import * as THREE from 'three'

const props = defineProps({
  name: {
    type: String,
    default: '灵灵'
  },
  emotion: {
    type: String,
    default: 'neutral'
  }
})

// 监听情绪变化
watch(() => props.emotion, (newEmotion) => {
  const moodMap = { positive: 'happy', negative: 'sad', neutral: 'neutral', curious: 'surprised' }
  const mood = moodMap[newEmotion] || 'neutral'
  setMood(mood)
})
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

const W = 248, H = 330
const emit = defineEmits(['speaking-start', 'speaking-end'])

const canvasRef = ref(null)
const loading = ref(true)
const isSpeaking = ref(false)

let renderer, scene, camera, rafId, currentAudioSource = null
let leftArmBone = null, rightArmBone = null, leftForeArmBone = null, rightForeArmBone = null
let leftArmBase = null, rightArmBase = null  // 基础姿势（不含手势）
let leftForeArmBase = null, rightForeArmBase = null
let headBone = null, headBase = null
let morphMeshes = []
let audioCtx = null
let avatarRoot = null

// animation state
let blinkPhase = 0, blinkVal = 0, blinkNext = 0
let breathe = 0
let lookX = 0, lookY = 0
let idleSmile = 0
let currentMood = 'neutral'  // 持续表情状态
let moodIntensity = 0        // 当前表情强度（0~1 渐入）

// ── Head movement state ──
let headTarget = [0, 0, 0]    // target Euler offset [tilX, rotY, tilZ]
let headCurrent = [0, 0, 0]   // current displayed offset
let headNextT = 0             // when to pick next head position

function updateHeadSpeaking(elapsed, energy) {
  if (!headBone || !headBase) return
  const nowSec = elapsed
  if (nowSec >= headNextT) {
    // Pick subtle random head position
    const intensity = Math.min(1, energy * 5 + 0.3)
    headTarget = [
      (Math.random() - 0.5) * 0.10 * intensity,  // tilt forward/back
      (Math.random() - 0.5) * 0.14 * intensity,   // turn left/right
      (Math.random() - 0.5) * 0.07 * intensity,   // tilt sideways
    ]
    headNextT = nowSec + 1.0 + Math.random() * 2.0
  }
  // Smooth blend toward target
  headCurrent[0] += (headTarget[0] - headCurrent[0]) * 0.08
  headCurrent[1] += (headTarget[1] - headCurrent[1]) * 0.08
  headCurrent[2] += (headTarget[2] - headCurrent[2]) * 0.08
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...headCurrent))
  headBone.quaternion.copy(headBase).multiply(q)
}

function resetHead() {
  headCurrent = [0, 0, 0]
  headTarget = [0, 0, 0]
  if (headBone && headBase) headBone.quaternion.copy(headBase)
}

// Chinese character → viseme mapping (按韵母分类，不同发音不同嘴型)
const PINYIN_VISEME = {}

// ── aa 大张嘴（a韵）：啊、大、妈、发、他、拉、沙、扎、擦 ──
for (const c of '阿啊大答打达妈马吗麻怕爬沙杀扎炸擦查茶差他她它那拿哪拉辣') PINYIN_VISEME[c] = 'aa'
// ── aa 带 a 的复合韵 ──
for (const c of '白百拜般办帮棒包保抱杯北被本鼻边变表别宾兵病') PINYIN_VISEME[c] = 'aa'
for (const c of '代带单但当到的得灯等地弟第点电店掉调定冬东动') PINYIN_VISEME[c] = 'aa'
for (const c of '该改概干感刚高告哥歌格个给根跟更工公功共') PINYIN_VISEME[c] = 'aa'
for (const c of '还海寒喊汉好号和河很红后候花华画话化坏欢环换黄回会混火或') PINYIN_VISEME[c] = 'aa'
for (const c of '几己计记技际季济家加价假间简见建将江讲交教较接街节姐解界') PINYIN_VISEME[c] = 'aa'
for (const c of '开看考科可课客空口哭苦快款况困扩') PINYIN_VISEME[c] = 'aa'
for (const c of '来兰蓝老乐了类冷') PINYIN_VISEME[c] = 'aa'
for (const c of '南男难脑内能') PINYIN_VISEME[c] = 'aa'
for (const c of '赛三散色森僧') PINYIN_VISEME[c] = 'aa'
for (const c of '太谈汤堂') PINYIN_VISEME[c] = 'aa'
for (const c of '在早造则怎增') PINYIN_VISEME[c] = 'aa'
for (const c of '才菜草参藏操层') PINYIN_VISEME[c] = 'aa'

// ── U 圆嘴（u/o/ü韵）：五、不、路、出、主、女、鱼 ──
for (const c of '五乌屋无吴午武舞务物误不布步部补普扑破') PINYIN_VISEME[c] = 'U'
for (const c of '读独度短断段对队多') PINYIN_VISEME[c] = 'U'
for (const c of '姑古故顾挂怪关观官管光广归鬼贵国果过') PINYIN_VISEME[c] = 'U'
for (const c of '苦哭快款况困扩') PINYIN_VISEME[c] = 'U'
for (const c of '路旅绿论落六龙流') PINYIN_VISEME[c] = 'U'
for (const c of '母木目') PINYIN_VISEME[c] = 'U'
for (const c of '农女暖') PINYIN_VISEME[c] = 'U'
for (const c of '入如') PINYIN_VISEME[c] = 'U'
for (const c of '书术树双谁水说思死四似送诉算虽岁所') PINYIN_VISEME[c] = 'U'
for (const c of '主住注祝装状准桌着') PINYIN_VISEME[c] = 'U'
for (const c of '出初处穿传窗床创春词此次从村存错') PINYIN_VISEME[c] = 'U'
for (const c of '鱼余愉雨语育元园原远院愿月于') PINYIN_VISEME[c] = 'U'
for (const c of '句据决觉') PINYIN_VISEME[c] = 'U'
for (const c of '取去全权确群区') PINYIN_VISEME[c] = 'U'
for (const c of '许选学雪修') PINYIN_VISEME[c] = 'U'

// ── I 扁嘴（i/ü韵）：一、比、你、西、里 ──
for (const c of '一衣医依比笔鼻必') PINYIN_VISEME[c] = 'I'
for (const c of '皮片飘票拼品平') PINYIN_VISEME[c] = 'I'
for (const c of '你年娘鸟牛') PINYIN_VISEME[c] = 'I'
for (const c of '里理力立利连脸练两亮列林灵另') PINYIN_VISEME[c] = 'I'
for (const c of '西息习喜戏系细下夏先现线相香想向像象小笑校些心新信星行形醒姓') PINYIN_VISEME[c] = 'I'
for (const c of '金今进近京经精睛景净究久酒旧就') PINYIN_VISEME[c] = 'I'
for (const c of '七齐其奇起气汽前钱强桥切亲青轻清请秋求') PINYIN_VISEME[c] = 'I'
for (const c of '米面苗秒民明名命') PINYIN_VISEME[c] = 'I'
for (const c of '呀牙雅亚夜业眼阳样要也野以已亿义议因音银英营迎用优由油游有又') PINYIN_VISEME[c] = 'I'
for (const c of '迷') PINYIN_VISEME[c] = 'I'

// ── O 圆唇（o/e韵）：哦、佛、喝 ──
for (const c of '哦噢佛否') PINYIN_VISEME[c] = 'O'
for (const c of '喝和河黑很') PINYIN_VISEME[c] = 'O'
for (const c of '特') PINYIN_VISEME[c] = 'O'

// ── kk/CH/SS 齿音/摩擦音（保持辅音区分，但幅度通过viseme控制）──
for (const c of '扎炸站张长掌找照者这真整正之知直只纸至志治中钟种重州周') PINYIN_VISEME[c] = 'CH'
for (const c of '产长场唱常超朝车沉成城吃池冲') PINYIN_VISEME[c] = 'CH'
for (const c of '杂') PINYIN_VISEME[c] = 'SS'
for (const c of '字走足族组祖最昨做作坐座') PINYIN_VISEME[c] = 'SS'
for (const c of '然让热人日') PINYIN_VISEME[c] = 'RR'
for (const c of '三散色森僧司') PINYIN_VISEME[c] = 'SS'
for (const c of '发法翻烦方房放飞非分风') PINYIN_VISEME[c] = 'FF'
for (const c of '夫服福副复付父负富否佛') PINYIN_VISEME[c] = 'FF'
for (const c of '特提天田条听庭同统头图土团推退') PINYIN_VISEME[c] = 'DD'

// ── 静音 ──
for (const c of ' ，。！？、；：""\'\'（）—… ') PINYIN_VISEME[c] = 'sil'

const VISEME_NAMES = ['viseme_sil','viseme_PP','viseme_FF','viseme_TH','viseme_DD','viseme_kk','viseme_CH','viseme_SS','viseme_nn','viseme_RR','viseme_aa','viseme_E','viseme_I','viseme_O','viseme_U']

// Morph alias: universal name → [possible target names]
// Supports both RPM (Wolf3D) and VRoid (VRM) formats
const MORPH_ALIASES = {
  'eyeBlinkLeft':    ['eyeBlinkLeft',    'Fcl_EYE_Close_L', 'Fcl_EYE_Close'],
  'eyeBlinkRight':   ['eyeBlinkRight',   'Fcl_EYE_Close_R', 'Fcl_EYE_Close'],
  'eyeLookUpLeft':   ['eyeLookUpLeft',   'Fcl_EYE_Sorrow'],
  'eyeLookDownLeft': ['eyeLookDownLeft'],
  'eyeLookUpRight':  ['eyeLookUpRight',  'Fcl_EYE_Sorrow'],
  'eyeLookDownRight':['eyeLookDownRight'],
  'eyeLookInLeft':   ['eyeLookInLeft'],
  'eyeLookOutLeft':  ['eyeLookOutLeft'],
  'eyeLookInRight':  ['eyeLookInRight'],
  'eyeLookOutRight': ['eyeLookOutRight'],
  'eyeWideLeft':     ['eyeWideLeft',     'Fcl_EYE_Surprised'],
  'eyeWideRight':    ['eyeWideRight',    'Fcl_EYE_Surprised'],
  'eyeSquintLeft':   ['eyeSquintLeft',   'Fcl_EYE_Fun'],
  'eyeSquintRight':  ['eyeSquintRight',  'Fcl_EYE_Fun'],
  'jawOpen':         ['jawOpen',         'Fcl_MTH_A'],
  'mouthSmileLeft':  ['mouthSmileLeft',  'Fcl_MTH_Joy'],
  'mouthSmileRight': ['mouthSmileRight', 'Fcl_MTH_Joy'],
  'mouthFrownLeft':  ['mouthFrownLeft',  'Fcl_MTH_Sorrow'],
  'mouthFrownRight': ['mouthFrownRight', 'Fcl_MTH_Sorrow'],
  'mouthPucker':     ['mouthPucker',     'Fcl_MTH_U'],
  'mouthFunnel':     ['mouthFunnel',     'Fcl_MTH_O'],
  'mouthClose':      ['mouthClose',      'Fcl_MTH_Close'],
  'mouthLeft':       ['mouthLeft'],
  'mouthRight':      ['mouthRight'],
  'browInnerUp':     ['browInnerUp',     'Fcl_BRW_Surprised'],
  'browDownLeft':    ['browDownLeft',    'Fcl_BRW_Angry'],
  'browDownRight':   ['browDownRight',   'Fcl_BRW_Angry'],
  'browOuterUpLeft': ['browOuterUpLeft'],
  'browOuterUpRight':['browOuterUpRight'],
  'cheekPuff':       ['cheekPuff'],
  'cheekSquintLeft': ['cheekSquintLeft', 'Fcl_EYE_Joy'],
  'cheekSquintRight':['cheekSquintRight','Fcl_EYE_Joy'],
  'noseSneerLeft':   ['noseSneerLeft'],
  'noseSneerRight':  ['noseSneerRight'],
  'tongueOut':       ['tongueOut'],
  'viseme_sil':      ['viseme_sil',      'Fcl_MTH_Close', 'Fcl_MTH_Neutral'],
  'viseme_aa':       ['viseme_aa',       'Fcl_MTH_A'],
  'viseme_E':        ['viseme_E',        'Fcl_MTH_E'],
  'viseme_I':        ['viseme_I',        'Fcl_MTH_I'],
  'viseme_O':        ['viseme_O',        'Fcl_MTH_O'],
  'viseme_U':        ['viseme_U',        'Fcl_MTH_U'],
  'viseme_PP':       ['viseme_PP',       'Fcl_MTH_Close'],
  'viseme_FF':       ['viseme_FF',       'Fcl_MTH_SkinFung'],
  'viseme_TH':       ['viseme_TH'],
  'viseme_DD':       ['viseme_DD'],
  'viseme_kk':       ['viseme_kk'],
  'viseme_CH':       ['viseme_CH'],
  'viseme_SS':       ['viseme_SS'],
  'viseme_nn':       ['viseme_nn'],
  'viseme_RR':       ['viseme_RR'],
}

// Resolved map: universal name → actual morph name on this model
let morphResolve = {}

function resolveMorphs() {
  morphResolve = {}
  // Collect all available morph names from all meshes
  const available = new Set()
  for (const mesh of morphMeshes) {
    if (mesh.morphTargetDictionary) {
      for (const name of Object.keys(mesh.morphTargetDictionary)) available.add(name)
    }
  }
  for (const [universal, aliases] of Object.entries(MORPH_ALIASES)) {
    for (const alias of aliases) {
      if (available.has(alias)) {
        morphResolve[universal] = alias
        break
      }
    }
  }
  console.log('[DigitalAvatar] Resolved morphs:', Object.keys(morphResolve).length, '/', Object.keys(MORPH_ALIASES).length)
}

function setMorph(name, value) {
  const resolved = morphResolve[name] || name
  for (const mesh of morphMeshes) {
    const idx = mesh.morphTargetDictionary[resolved]
    if (idx !== undefined) mesh.morphTargetInfluences[idx] = value
  }
}

function getMorph(name) {
  const resolved = morphResolve[name] || name
  for (const mesh of morphMeshes) {
    const idx = mesh.morphTargetDictionary[resolved]
    if (idx !== undefined) return mesh.morphTargetInfluences[idx]
  }
  return 0
}

function resetMorphs() {
  for (const mesh of morphMeshes) {
    if (!mesh.morphTargetInfluences) continue
    for (let i = 0; i < mesh.morphTargetInfluences.length; i++) {
      mesh.morphTargetInfluences[i] = 0
    }
  }
}

// 只重置口型相关morph，保留表情
function resetVisemes() {
  for (const v of VISEME_NAMES) setMorph(v, 0)
  setMorph('jawOpen', 0)
  setMorph('mouthPucker', 0)
  setMorph('mouthFunnel', 0)
  setMorph('mouthClose', 0)
  setMorph('mouthLeft', 0)
  setMorph('mouthRight', 0)
}

function initScene(canvas) {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' })
  // 高分辨率渲染：3倍像素，CSS控制显示大小
  renderer.setPixelRatio(3)
  renderer.setSize(W, H, false)
  renderer.setClearColor(0xf5f0e8, 1)
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.3

  scene = new THREE.Scene()

  camera = new THREE.PerspectiveCamera(24, W / H, 0.1, 100)
  camera.position.set(0, 1.48, 2.4)
  camera.lookAt(0, 1.45, 0)

  // 增强照明，让人物更清晰明亮
  scene.add(new THREE.AmbientLight(0xffffff, 1.4))
  const key = new THREE.DirectionalLight(0xffffff, 1.8)
  key.position.set(0.5, 2, 2)
  scene.add(key)
  const fill = new THREE.DirectionalLight(0xddeeff, 0.8)
  fill.position.set(-2, 1.5, 1)
  scene.add(fill)
  const rim = new THREE.DirectionalLight(0xffeedd, 0.7)
  rim.position.set(0, 2.5, -1.5)
  scene.add(rim)
  const front = new THREE.DirectionalLight(0xffffff, 0.6)
  front.position.set(0, 1, 3)
  scene.add(front)
}

function animate() {
  rafId = requestAnimationFrame(animate)
  const now = performance.now()
  breathe += 0.016

  // ── natural blink ──
  if (blinkNext === 0) blinkNext = now + 1500 + Math.random() * 2500
  if (blinkPhase === 0 && now >= blinkNext) blinkPhase = 1
  if (blinkPhase === 1) {
    blinkVal = Math.min(1, blinkVal + 0.18)
    if (blinkVal >= 1) blinkPhase = 2
  }
  if (blinkPhase === 2) {
    blinkVal = Math.max(0, blinkVal - 0.14)
    if (blinkVal <= 0) {
      blinkVal = 0; blinkPhase = 0
      blinkNext = now + 2000 + Math.random() * 4000
      if (Math.random() < 0.08) blinkNext = now + 150
    }
  }
  setMorph('eyeBlinkLeft', blinkVal)
  setMorph('eyeBlinkRight', blinkVal)

  // ── eye saccade ──
  if (Math.random() < 0.004) {
    lookX = (Math.random() - 0.5) * 1.0
    lookY = (Math.random() - 0.5) * 0.6
    setTimeout(() => { lookX *= 0.3; lookY *= 0.3 }, 300 + Math.random() * 500)
    setTimeout(() => { lookX = 0; lookY = 0 }, 600 + Math.random() * 400)
  }
  setMorph('eyeLookDownLeft', Math.max(0, -lookY * 0.4))
  setMorph('eyeLookUpLeft', Math.max(0, lookY * 0.4))
  setMorph('eyeLookDownRight', Math.max(0, -lookY * 0.4))
  setMorph('eyeLookUpRight', Math.max(0, lookY * 0.4))
  // Horizontal: very subtle, avoid cross-eyed
  if (Math.abs(lookX) > 0.15) {
    setMorph('eyeLookInLeft', Math.max(0, lookX * 0.08))
    setMorph('eyeLookOutLeft', Math.max(0, -lookX * 0.25))
    setMorph('eyeLookInRight', Math.max(0, -lookX * 0.08))
    setMorph('eyeLookOutRight', Math.max(0, lookX * 0.25))
  } else {
    setMorph('eyeLookInLeft', 0); setMorph('eyeLookOutLeft', 0)
    setMorph('eyeLookInRight', 0); setMorph('eyeLookOutRight', 0)
  }

  // ── 持续表情：mood 渐入，每帧应用 ──
  if (!isSpeaking.value) {
    // 表情渐入速度（快速出现）
    moodIntensity += (1 - moodIntensity) * 0.15

    const preset = MOOD_PRESETS[currentMood] || {}

    const allExprMorphs = [
      'mouthSmileLeft', 'mouthSmileRight', 'mouthFrownLeft', 'mouthFrownRight',
      'browInnerUp', 'browDownLeft', 'browDownRight',
      'browOuterUpLeft', 'browOuterUpRight',
      'cheekSquintLeft', 'cheekSquintRight',
      'eyeSquintLeft', 'eyeSquintRight',
      'eyeWideLeft', 'eyeWideRight',
      'noseSneerLeft', 'noseSneerRight',
    ]

    for (const m of allExprMorphs) {
      const target = (preset[m] || 0) * moodIntensity
      const current = getMorph(m)
      // 快速到位
      setMorph(m, current + (target - current) * 0.18)
    }
  }

  renderer.render(scene, camera)
}

function getAudioCtx() {
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)()
  return audioCtx
}

// ── public API ──

function speakWithAudio(audioUrl, text) {
  return new Promise(async (resolve) => {
    try {
      isSpeaking.value = true
      emit('speaking-start')

      // Reset head movement state
      headNextT = 0.5

      const ctx = getAudioCtx()
      if (ctx.state === 'suspended') await ctx.resume()

      const textChars = [...(text || '')]
      let charIdx = 0
      let pauseFrames = 0  // 标点停顿计数器

      const resp = await fetch(audioUrl)
      const buf = await resp.arrayBuffer()
      const audioBuffer = await ctx.decodeAudioData(buf)

      const source = ctx.createBufferSource()
      source.buffer = audioBuffer
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 512
      source.connect(analyser)
      analyser.connect(ctx.destination)

      // 停掉上一段音频
      if (currentAudioSource) {
        try { currentAudioSource.stop() } catch (e) {}
      }
      currentAudioSource = source

      const duration = audioBuffer.duration
      const startTime = ctx.currentTime
      source.start()

      const freqBins = analyser.frequencyBinCount
      const dataArray = new Uint8Array(freqBins)

      // Smooth state
      let jawSmooth = 0
      let smileSmooth = 0
      let browSmooth = 0
      let cheekSmooth = 0
      let targetViseme = 'sil'
      let visemeSmooth = {}  // viseme name → current smooth value
      for (const v of VISEME_NAMES) visemeSmooth[v] = 0
      let envFast = 0   // fast envelope for jaw (tracks peaks)
      let envSlow = 0   // slow envelope for overall energy
      let prevEnvFast = 0
      let lastNonSil = 'aa'

      const tick = setInterval(() => {
        analyser.getByteFrequencyData(dataArray)

        // ── Multi-band audio energy ──
        const band1End = Math.floor(freqBins * 0.15)
        const band2End = Math.floor(freqBins * 0.55)
        const band3End = Math.floor(freqBins * 0.85)

        let lowSum = 0, midSum = 0, highSum = 0
        for (let i = 0; i < band1End; i++) lowSum += dataArray[i] / 255
        for (let i = band1End; i < band2End; i++) midSum += dataArray[i] / 255
        for (let i = band2End; i < band3End; i++) highSum += dataArray[i] / 255

        let rawLow = lowSum / band1End
        let rawMid = midSum / (band2End - band1End)
        let rawHigh = highSum / (band3End - band2End)
        let rawVol = rawLow * 0.5 + rawMid * 0.35 + rawHigh * 0.15

        // ── Envelope tracking ──
        const fastAttack = 0.78   // 更快响应音节开始
        const fastRelease = 0.62  // 更快闭嘴，音节间干净利落
        if (rawVol > envFast) {
          envFast += (rawVol - envFast) * fastAttack
        } else {
          envFast += (rawVol - envFast) * fastRelease
        }
        envSlow += (rawVol - envSlow) * 0.08

        const isSyllablePeak = envFast > prevEnvFast + 0.004
        prevEnvFast = envFast

        // ── Viseme from text + 标点停顿 ──
        const elapsed = ctx.currentTime - startTime
        const progress = Math.min(1, elapsed / duration)
        const targetChar = Math.floor(progress * textChars.length)

        // 推进字符，检测标点触发停顿
        while (charIdx <= targetChar && charIdx < textChars.length) {
          const ch = textChars[charIdx]
          const mapped = PINYIN_VISEME[ch]
          if (mapped && mapped !== 'sil') lastNonSil = mapped
          // 标点符号 → 强制闭嘴若干帧
          if (mapped === 'sil') {
            if ('，。！？、'.includes(ch)) pauseFrames = 10       // 短停顿 ~250ms
            else if ('；：…'.includes(ch)) pauseFrames = 16       // 中停顿 ~400ms
            else pauseFrames = 6                                  // 其他标点 ~150ms
          }
          charIdx++
        }

        // 偒顿期间强制闭嘴
        if (pauseFrames > 0) {
          pauseFrames--
          targetViseme = 'sil'
        } else {
          targetViseme = envFast < 0.010 ? 'sil' : lastNonSil
        }

        // ── Jaw: 自然平缓，不要跟着每个音节跳 ──
        // 正常人说话时下巴几乎不动，主要靠嘴唇和舌头变化嘴型
        let jawGoal = 0.005
        if (pauseFrames > 0) {
          jawGoal = 0.003
        } else if (envSlow > 0.015) {
          // 只跟慢速包络（整体语速），不跟每个音节
          jawGoal = 0.008 + Math.min(0.05, envSlow * 0.12)
        }
        // 非常平缓的过渡
        jawSmooth += (jawGoal - jawSmooth) * 0.12
        setMorph('jawOpen', jawSmooth)

        // ── Viseme morphs：嘴型变化是说话的核心 ──
        for (const v of VISEME_NAMES) {
          const isTarget = (v === 'viseme_' + targetViseme)
          let goal = 0
          if (isTarget && targetViseme !== 'sil') {
            const visLevel = Math.pow(envFast, 0.45)
            goal = Math.min(0.32, visLevel * 0.50)
          }
          // 切换快一些让嘴型变化明显
          const spd = isTarget ? 0.50 : 0.40
          visemeSmooth[v] += (goal - visemeSmooth[v]) * spd
          setMorph(v, visemeSmooth[v])
        }

        // ── 微笑：说话驱动 + 情绪叠加 ──
        const mood = MOOD_PRESETS[currentMood] || {}
        const moodSmile = (mood.mouthSmileLeft || 0) * 0.6  // 情绪微笑（说话时减弱一些）
        const smileBase = 0.03
        const smileSpeech = envFast > 0.015 ? 0.05 : 0
        const smileGoal = smileBase + smileSpeech + moodSmile
        smileSmooth += (smileGoal - smileSmooth) * 0.08
        setMorph('mouthSmileLeft', smileSmooth)
        setMorph('mouthSmileRight', smileSmooth)

        // ── 眉毛：说话驱动 + 情绪叠加 ──
        const moodBrowUp = (mood.browInnerUp || 0) * 0.5
        const moodBrowDown = (mood.browDownLeft || 0) * 0.5
        let browGoal = moodBrowUp - moodBrowDown  // 情绪基调
        if (envFast > 0.035) {
          browGoal += Math.min(0.10, envFast * 0.5)
        }
        browSmooth += (browGoal - browSmooth) * 0.12
        setMorph('browInnerUp', Math.max(0, browSmooth * 0.6))
        setMorph('browOuterUpLeft', Math.max(0, browSmooth * 0.3))
        setMorph('browOuterUpRight', Math.max(0, browSmooth * 0.3))
        // 皱眉方向
        setMorph('browDownLeft', Math.max(0, -browSmooth * 0.4))
        setMorph('browDownRight', Math.max(0, -browSmooth * 0.4))

        // ── 脸颊：配合微笑 ──
        const moodCheek = (mood.cheekSquintLeft || 0) * 0.4
        const cheekGoal = (smileSmooth > 0.06 ? smileSmooth * 0.4 : 0) + moodCheek
        cheekSmooth += (cheekGoal - cheekSmooth) * 0.10
        setMorph('cheekSquintLeft', cheekSmooth)
        setMorph('cheekSquintRight', cheekSmooth)

        // ── 眯眼（关心情绪时）──
        const moodSquint = (mood.eyeSquintLeft || 0) * 0.4
        if (moodSquint > 0) {
          setMorph('eyeSquintLeft', moodSquint)
          setMorph('eyeSquintRight', moodSquint)
        }

        // ── 皱鼻（关心情绪时）──
        const moodNose = (mood.noseSneerLeft || 0) * 0.3
        if (moodNose > 0) {
          setMorph('noseSneerLeft', moodNose)
          setMorph('noseSneerRight', moodNose)
        }

        // ── 嘴型细节：微妙变化 ──
        const puckerGoal = (targetViseme === 'U' || targetViseme === 'PP')
          ? Math.min(0.10, envFast * 0.6) : 0
        setMorph('mouthPucker', getMorph('mouthPucker') + (puckerGoal - getMorph('mouthPucker')) * 0.30)

        const funnelGoal = targetViseme === 'O'
          ? Math.min(0.08, envFast * 0.5) : 0
        setMorph('mouthFunnel', getMorph('mouthFunnel') + (funnelGoal - getMorph('mouthFunnel')) * 0.30)

        // ── 手臂保持竖直不动 ──
        // 基础姿势已设定，无需额外动画

        // ── 头部轻微晃动 ──
        updateHeadSpeaking(elapsed, envFast)

      }, 25)

      source.onended = () => {
        clearInterval(tick)
        // Graceful close: 只淡出嘴型，保留表情
        let fadeFrames = 15
        const fadeInterval = setInterval(() => {
          fadeFrames--
          jawSmooth *= 0.85; setMorph('jawOpen', jawSmooth)
          for (const v of VISEME_NAMES) {
            visemeSmooth[v] *= 0.82
            setMorph(v, visemeSmooth[v])
          }
          setMorph('mouthPucker', getMorph('mouthPucker') * 0.82)
          setMorph('mouthFunnel', getMorph('mouthFunnel') * 0.82)
          if (fadeFrames <= 0) {
            clearInterval(fadeInterval)
            resetMorphs()
            // 手臂回到基础姿势
            if (leftArmBone && leftArmBase) leftArmBone.quaternion.copy(leftArmBase)
            if (rightArmBone && rightArmBase) rightArmBone.quaternion.copy(rightArmBase)
            if (leftForeArmBone && leftForeArmBase) leftForeArmBone.quaternion.copy(leftForeArmBase)
            if (rightForeArmBone && rightForeArmBase) rightForeArmBone.quaternion.copy(rightForeArmBase)
            resetHead()
          }
        }, 25)
        isSpeaking.value = false
        currentAudioSource = null
        emit('speaking-end')
        resolve()
      }
    } catch (err) {
      console.error('[DigitalAvatar] speak error:', err)
      resetVisemes()
      isSpeaking.value = false
      emit('speaking-end')
      resolve()
    }
  })
}

function stopSpeaking() {
  // 停止正在播放的音频
  if (currentAudioSource) {
    try { currentAudioSource.stop() } catch (e) {}
    currentAudioSource = null
  }
  // 手臂回到基础姿势
  if (leftArmBone && leftArmBase) leftArmBone.quaternion.copy(leftArmBase)
  if (rightArmBone && rightArmBase) rightArmBone.quaternion.copy(rightArmBase)
  if (leftForeArmBone && leftForeArmBase) leftForeArmBone.quaternion.copy(leftForeArmBase)
  if (rightForeArmBone && rightForeArmBase) rightForeArmBone.quaternion.copy(rightForeArmBase)
  resetHead()
  // 只重置嘴型，保留表情
  resetVisemes()
  isSpeaking.value = false
  emit('speaking-end')
}

// 表情预设参数（值越大越明显）
const MOOD_PRESETS = {
  neutral: {},
  happy: {
    mouthSmileLeft: 0.55, mouthSmileRight: 0.55,
    browInnerUp: 0.25, cheekSquintLeft: 0.40, cheekSquintRight: 0.40,
  },
  sad: {
    mouthFrownLeft: 0.55, mouthFrownRight: 0.55,
    browInnerUp: 0.50, browDownLeft: 0.25, browDownRight: 0.25,
  },
  surprised: {
    eyeWideLeft: 0.70, eyeWideRight: 0.70,
    browInnerUp: 0.60, jawOpen: 0.18,
  },
  concerned: {
    mouthFrownLeft: 0.40, mouthFrownRight: 0.40,
    browInnerUp: 0.50, browDownLeft: 0.25, browDownRight: 0.25,
    eyeSquintLeft: 0.20, eyeSquintRight: 0.20,
    noseSneerLeft: 0.10, noseSneerRight: 0.10,
  },
  excited: {
    mouthSmileLeft: 0.75, mouthSmileRight: 0.75,
    browInnerUp: 0.45, cheekSquintLeft: 0.55, cheekSquintRight: 0.55,
    eyeWideLeft: 0.30, eyeWideRight: 0.30,
  },
}

function setMood(mood) {
  currentMood = mood
  moodIntensity = 0  // 重置渐入，从0开始过渡到新表情
}

defineExpose({ speakWithAudio, stopSpeaking, setMood })

onMounted(async () => {
  initScene(canvasRef.value)

  const loader = new GLTFLoader()
  try {
    const gltf = await loader.loadAsync('/assets/avatar/avatar.glb')
    avatarRoot = gltf.scene

    // Collect all meshes with morph targets
    gltf.scene.traverse(child => {
      if (child.isMesh && child.morphTargetInfluences && child.morphTargetInfluences.length > 0) {
        morphMeshes.push(child)
        child.frustumCulled = false
      }
      // Also collect meshes without morph targets for visibility tweaks
      if (child.isMesh) child.frustumCulled = false
    })

    // Resolve morph name aliases for this model
    resolveMorphs()

    // Arms straight down from T-pose, hide glasses, restyle hair & skin
    const bones = {}
    let hairMesh = null
    gltf.scene.traverse(child => {
      if (child.isBone) bones[child.name] = child
      if (child.isMesh) {
        if (child.name === 'Wolf3D_Glasses') child.visible = false
        if (child.name === 'Wolf3D_Hair') hairMesh = child
        // Whiter skin - brighten via emissive glow
        if (child.name === 'Wolf3D_Head' || child.name === 'Wolf3D_Body') {
          if (child.material) {
            child.material.emissive.set(0x807060)
            child.material.emissiveIntensity = 0.35
          }
        }
        if (child.name === 'Wolf3D_Body') {
          if (child.material) {
            child.material.emissive.set(0x807060)
            child.material.emissiveIntensity = 0.35
          }
        }
        // 旗袍材质由 Blender 在模型中设定，前端不再覆盖
      }
    })

    // Hair shape modified in Blender (see fix_hair.py)
    // Fix cross-eyed via morph targets only (don't move eye bones - changes shape)
    // Arms hang straight down from T-pose
    const armDrop = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -1.1)
    if (bones.LeftArm) bones.LeftArm.quaternion.premultiply(armDrop)
    const armDropR = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), 1.1)
    if (bones.RightArm) bones.RightArm.quaternion.premultiply(armDropR)
    // Forearms swing inward to cross in front of abdomen, backs of hands outward
    const leftForeSwing = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), 0.8)
    if (bones.LeftForeArm) bones.LeftForeArm.quaternion.premultiply(leftForeSwing)
    const rightForeSwing = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -0.8)
    if (bones.RightForeArm) bones.RightForeArm.quaternion.premultiply(rightForeSwing)

    // 保存骨骼引用和基础姿势
    leftArmBone = bones.LeftArm || null
    rightArmBone = bones.RightArm || null
    leftForeArmBone = bones.LeftForeArm || null
    rightForeArmBone = bones.RightForeArm || null
    headBone = bones.Head || null
    if (leftArmBone) leftArmBase = leftArmBone.quaternion.clone()
    if (rightArmBone) rightArmBase = rightArmBone.quaternion.clone()
    if (leftForeArmBone) leftForeArmBase = leftForeArmBone.quaternion.clone()
    if (rightForeArmBone) rightForeArmBase = rightForeArmBone.quaternion.clone()
    if (headBone) headBase = headBone.quaternion.clone()

    scene.add(gltf.scene)
    loading.value = false
    animate()

    // Initial state
    setMorph('viseme_sil', 0.5)
    console.log(`[DigitalAvatar] Loaded ${morphMeshes.length} morph meshes, ${morphMeshes[0]?.morphTargetInfluences?.length || 0} targets`)
  } catch (err) {
    console.error('[DigitalAvatar] GLB load error:', err)
    loading.value = false
  }
})

onUnmounted(() => {
  if (rafId) cancelAnimationFrame(rafId)
  if (renderer) renderer.dispose()
  if (audioCtx) audioCtx.close().catch(() => {})
})
</script>

<style scoped>
.avatar-wrap { display: flex; flex-direction: column; align-items: center; padding: 12px 16px 8px; }
.avatar-stage { position: relative; width: 248px; height: 330px; border-radius: 16px; overflow: hidden; box-shadow: 0 8px 32px rgba(0,0,0,0.15); background: #f5f0e8; }
.avatar-canvas { display: block; width: 248px; height: 330px; image-rendering: auto; }
.loading-overlay { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; background: rgba(15,15,35,0.92); gap: 12px; }
.spinner { width: 28px; height: 28px; border: 2.5px solid rgba(255,255,255,0.15); border-top-color: rgba(255,255,255,0.75); border-radius: 50%; animation: spin 0.7s linear infinite; }
.loading-overlay span { color: rgba(255,255,255,0.6); font-size: 12px; }
@keyframes spin { to { transform: rotate(360deg); } }
.status-bar { margin-top: 10px; font-size: 12px; color: #9ca3af; }
.status-idle { display: flex; align-items: center; gap: 6px; }
.dot { width: 6px; height: 6px; background: #67c23a; border-radius: 50%; box-shadow: 0 0 6px rgba(103,194,58,0.4); }
.status-speaking { color: #5b6abf; display: flex; align-items: center; gap: 8px; font-weight: 500; }
.wave { display: inline-flex; gap: 2px; align-items: center; height: 14px; }
.wave i { width: 3px; height: 4px; background: #5b6abf; border-radius: 2px; display: block; animation: wv 0.5s infinite alternate; }
.wave i:nth-child(2) { animation-delay: 0.1s; }
.wave i:nth-child(3) { animation-delay: 0.2s; }
.wave i:nth-child(4) { animation-delay: 0.3s; }
@keyframes wv { from { height: 4px; opacity: 0.5; } to { height: 14px; opacity: 1; } }
</style>
