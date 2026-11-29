<template>
  <main class="container">
    <header class="heading">
      <p class="eyebrow">PATROL SIMULATOR</p>
      <h1>智能巡检机器人二维仿真系统</h1>
      <p class="intro">通过手动指令控制机器人移动，并实时查看位置、朝向与运行状态。</p>
    </header>

    <section class="main">
      <div class="map-wrap">
        <canvas ref="canvasRef" width="500" height="500" class="map" aria-label="巡检机器人二维地图"></canvas>
        <div class="legend" aria-label="地图图例">
          <span><i class="legend-robot"></i>机器人</span>
          <span><i class="legend-obstacle"></i>障碍物</span>
          <span><i class="legend-road"></i>可通行区域</span>
        </div>
      </div>

      <aside class="panel">
        <div>
          <p class="panel-kicker">实时状态</p>
          <h2>控制面板</h2>
        </div>

        <dl class="state-grid">
          <div>
            <dt>当前坐标</dt>
            <dd>({{ robot.x }}, {{ robot.y }})</dd>
          </div>
          <div>
            <dt>当前朝向</dt>
            <dd>{{ directionLabel }} · {{ robot.heading }}°</dd>
          </div>
          <div>
            <dt>运行状态</dt>
            <dd><span class="status" :class="robot.status">{{ statusLabel }}</span></dd>
          </div>
        </dl>

        <div class="d-pad" aria-label="机器人方向控制">
          <button type="button" :disabled="isMoving" @click="move(0, -20)">↑ 向上</button>
          <div>
            <button type="button" :disabled="isMoving" @click="move(-20, 0)">← 向左</button>
            <button type="button" :disabled="isMoving" @click="move(20, 0)">向右 →</button>
          </div>
          <button type="button" :disabled="isMoving" @click="move(0, 20)">↓ 向下</button>
        </div>

        <p class="connection" :class="{ error }">
          {{ error || '已连接后端，状态每秒自动刷新' }}
        </p>
      </aside>
    </section>
  </main>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api'
).replace(/\/$/, '')
const DIRECTION_LABELS = {
  east: '向东',
  south: '向南',
  west: '向西',
  north: '向北',
}
const STATUS_LABELS = {
  idle: '待命',
  moving: '移动中',
}

const canvasRef = ref(null)
const robot = ref({
  x: 250,
  y: 250,
  heading: 0,
  direction: 'east',
  status: 'idle',
})
const obstacles = ref([])
const error = ref('')
const isMoving = ref(false)
let ctx = null
let timer = null

const directionLabel = computed(() => DIRECTION_LABELS[robot.value.direction] || robot.value.direction)
const statusLabel = computed(() => STATUS_LABELS[robot.value.status] || robot.value.status)

const request = async (path, options) => {
  const response = await fetch(`${API_BASE_URL}${path}`, options)
  if (!response.ok) {
    throw new Error(`请求失败（HTTP ${response.status}）`)
  }
  return response.json()
}

const fetchStatus = async () => {
  try {
    const data = await request('/status')
    robot.value = data.robot
    obstacles.value = data.obstacles || []
    error.value = ''
    draw()
  } catch (err) {
    error.value = `后端未连接：${err.message}`
    console.error(error.value, err)
  }
}

const move = async (dx, dy) => {
  isMoving.value = true
  try {
    const data = await request('/move', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dx, dy }),
    })
    robot.value = data.robot
    error.value = ''
    draw()
  } catch (err) {
    error.value = `通信失败：${err.message}`
    console.error(error.value, err)
  } finally {
    isMoving.value = false
  }
}

const draw = () => {
  if (!ctx) return

  ctx.clearRect(0, 0, 500, 500)
  ctx.fillStyle = '#f7f9fb'
  ctx.fillRect(0, 0, 500, 500)

  ctx.strokeStyle = '#e5eaf0'
  ctx.lineWidth = 1
  for (let i = 0; i <= 500; i += 50) {
    ctx.beginPath()
    ctx.moveTo(i, 0)
    ctx.lineTo(i, 500)
    ctx.stroke()
    ctx.beginPath()
    ctx.moveTo(0, i)
    ctx.lineTo(500, i)
    ctx.stroke()
  }

  ctx.fillStyle = '#cad3df'
  obstacles.value.forEach((obstacle) => {
    ctx.fillRect(obstacle.x, obstacle.y, obstacle.w, obstacle.h)
  })

  ctx.strokeStyle = '#243746'
  ctx.lineWidth = 3
  ctx.strokeRect(1.5, 1.5, 497, 497)

  const heading = ((robot.value.heading ?? 0) * Math.PI) / 180
  const tipX = robot.value.x + Math.cos(heading) * 28
  const tipY = robot.value.y + Math.sin(heading) * 28

  ctx.beginPath()
  ctx.moveTo(robot.value.x, robot.value.y)
  ctx.lineTo(tipX, tipY)
  ctx.strokeStyle = '#0f766e'
  ctx.lineWidth = 5
  ctx.lineCap = 'round'
  ctx.stroke()

  ctx.beginPath()
  ctx.arc(robot.value.x, robot.value.y, 15, 0, Math.PI * 2)
  ctx.fillStyle = '#14b8a6'
  ctx.fill()
  ctx.strokeStyle = '#0f766e'
  ctx.lineWidth = 3
  ctx.stroke()
}

onMounted(() => {
  ctx = canvasRef.value.getContext('2d')
  fetchStatus()
  timer = window.setInterval(fetchStatus, 1000)
})

onUnmounted(() => {
  window.clearInterval(timer)
})
</script>

<style>
:root {
  color: #243746;
  background: #eef3f6;
  font-family: Inter, "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
  font-synthesis: none;
  text-rendering: optimizeLegibility;
}

* {
  box-sizing: border-box;
}

body {
  min-width: 320px;
  min-height: 100vh;
  margin: 0;
  background:
    radial-gradient(circle at 15% 5%, rgba(20, 184, 166, 0.12), transparent 30rem),
    #eef3f6;
}

button {
  font: inherit;
}

#app {
  min-height: 100vh;
}

.container {
  width: min(1080px, calc(100% - 40px));
  margin: 0 auto;
  padding: 48px 0 56px;
}

.heading {
  max-width: 720px;
  margin-bottom: 28px;
}

.eyebrow {
  margin: 0 0 8px;
  color: #0f766e;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.2em;
}

.container h1 {
  margin: 0;
  color: #162733;
  font-size: clamp(30px, 5vw, 52px);
  font-weight: 750;
  letter-spacing: -0.045em;
  line-height: 1.12;
}

.intro {
  margin: 14px 0 0;
  color: #5c7080;
  font-size: 16px;
  line-height: 1.7;
}

.main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 20px;
  align-items: start;
}

.map-wrap,
.panel {
  border: 1px solid rgba(36, 55, 70, 0.12);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 18px 45px rgba(27, 48, 61, 0.08);
}

.map-wrap {
  overflow: hidden;
}

.map {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 1;
}

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  padding: 13px 18px;
  border-top: 1px solid #e5eaf0;
  color: #5c7080;
  font-size: 13px;
}

.legend span {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}

.legend i {
  display: inline-block;
  width: 11px;
  height: 11px;
  border-radius: 3px;
}

.legend-robot {
  border-radius: 50% !important;
  background: #14b8a6;
}

.legend-obstacle {
  background: #cad3df;
}

.legend-road {
  border: 1px solid #e5eaf0;
  background: #f7f9fb;
}

.panel {
  padding: 24px;
}

.panel-kicker {
  margin: 0 0 4px;
  color: #0f766e;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.14em;
}

.panel h2 {
  margin: 0;
  color: #162733;
  font-size: 24px;
}

.state-grid {
  display: grid;
  gap: 1px;
  overflow: hidden;
  margin: 22px 0 0;
  border: 1px solid #e5eaf0;
  border-radius: 12px;
  background: #e5eaf0;
}

.state-grid div {
  padding: 13px 14px;
  background: #fff;
}

.state-grid dt {
  color: #8193a0;
  font-size: 12px;
}

.state-grid dd {
  margin: 5px 0 0;
  color: #203541;
  font-weight: 700;
}

.status {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 13px;
}

.status.idle {
  color: #526675;
  background: #edf1f4;
}

.status.moving {
  color: #0f766e;
  background: #ccfbf1;
}

.d-pad {
  display: grid;
  justify-items: center;
  gap: 9px;
  margin-top: 22px;
}

.d-pad div {
  display: flex;
  gap: 9px;
}

.d-pad button {
  min-width: 94px;
  padding: 11px 13px;
  border: 1px solid #cfd9e1;
  border-radius: 10px;
  color: #203541;
  background: #fff;
  cursor: pointer;
  transition: 140ms ease;
}

.d-pad button:hover:not(:disabled) {
  border-color: #0f9f90;
  color: #0f766e;
  transform: translateY(-1px);
}

.d-pad button:active:not(:disabled) {
  transform: translateY(1px);
}

.d-pad button:disabled {
  cursor: wait;
  opacity: 0.55;
}

.connection {
  margin: 18px 0 0;
  color: #738696;
  font-size: 12px;
  line-height: 1.55;
}

.connection.error {
  color: #b42318;
}

@media (max-width: 800px) {
  .container {
    width: min(620px, calc(100% - 28px));
    padding-top: 30px;
  }

  .main {
    grid-template-columns: 1fr;
  }

  .panel {
    padding: 20px;
  }
}
</style>
