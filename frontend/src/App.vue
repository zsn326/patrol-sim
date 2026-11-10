<template>
  <div class="container">
    <h1>🤖 智能巡检机器人仿真系统</h1>
    <div class="main">
      <!-- 画布区域 -->
      <canvas ref="canvasRef" width="500" height="500" class="map"></canvas>
      
      <!-- 控制面板 -->
      <div class="panel">
        <h3>控制面板</h3>
        <p>当前坐标: ({{ robot.x }}, {{ robot.y }})</p >
        <p>状态: <span :class="robot.status">{{ robot.status }}</span></p >
        <div class="d-pad">
          <button @click="move(0, -20)">⬆️ 上</button>
          <div>
            <button @click="move(-20, 0)">⬅️ 左</button>
            <button @click="move(20, 0)">➡️ 右</button>
          </div>
          <button @click="move(0, 20)">⬇️ 下</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const canvasRef = ref(null)
const robot = ref({ x: 250, y: 250, status: 'idle' })
const obstacles = ref([])
let ctx = null
let timer = null

// 获取后端状态
const fetchStatus = async () => {
  try {
    const res = await fetch('http://127.0.0.1:8000/api/status')
    const data = await res.json()
    robot.value = data.robot
    obstacles.value = data.obstacles
    draw()
  } catch (e) {
    console.error("后端未连接", e)
  }
}

// 发送移动指令
const move = async (dx, dy) => {
  try {
    await fetch('http://127.0.0.1:8000/api/move', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dx, dy })
    })
    fetchStatus() // 移动后刷新状态
  } catch (e) {
    console.error("通信失败", e)
  }
}

// 绘制地图
const draw = () => {
  if (!ctx) return
  ctx.clearRect(0, 0, 500, 500)
  
  // 画网格
  ctx.strokeStyle = '#eee'
  for(let i=0; i<=500; i+=50) {
    ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 500); ctx.stroke()
    ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(500, i); ctx.stroke()
  }

  // 画障碍物
  ctx.fillStyle = '#ccc'
  obstacles.value.forEach(obs => {
    ctx.fillRect(obs.x, obs.y, obs.w, obs.h)
  })

  // 画机器人
  ctx.beginPath()
  ctx.arc(robot.value.x, robot.value.y, 15, 0, Math.PI * 2)
  ctx.fillStyle = '#42b983'
  ctx.fill()
  ctx.strokeStyle = '#2c3e50'
  ctx.stroke()
}

onMounted(() => {
  ctx = canvasRef.value.getContext('2d')
  fetchStatus()
  // 每 1 秒轮询一次状态
  timer = setInterval(fetchStatus, 1000)
})

onUnmounted(() => {
  clearInterval(timer)
})
</script>

<style>
.container { font-family: sans-serif; text-align: center; }
.main { display: flex; justify-content: center; gap: 20px; margin-top: 20px; }
.map { border: 2px solid #333; background: #f9f9f9; }
.panel { border: 1px solid #ddd; padding: 20px; border-radius: 8px; width: 200px;}
.d-pad { display: flex; flex-direction: column; align-items: center; gap: 10px; margin-top: 20px; }
.d-pad div { display: flex; gap: 10px; }
button { padding: 10px 15px; cursor: pointer; border-radius: 5px; border: 1px solid #ccc; background: white;}
button:active { background: #eee; }
.idle { color: gray; }
.moving { color: green; font-weight: bold; }
</style>