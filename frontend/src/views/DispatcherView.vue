<template>
  <main class="container">
    <header class="heading">
      <nav class="role-nav" aria-label="角色视角">
        <span class="active">调度员视角</span>
        <RouterLink to="/manager">厂长视角</RouterLink>
      </nav>
      <p class="eyebrow">PATROL SIMULATOR</p>
      <h1>智能巡检机器人二维仿真系统</h1>
      <p class="intro">导入厂区底图、绘制障碍物并使用 A* 预览可通行路线，同时保留手动控制能力。</p>
    </header>

    <section class="main">
      <div class="map-wrap">
        <div class="map-toolbar">
          <label class="upload-button">
            上传底图
            <input type="file" accept="image/png,image/jpeg,image/webp" @change="handleBaseImage" />
          </label>

          <div class="tool-group" aria-label="场景编辑工具">
            <button
              v-for="tool in tools"
              :key="tool.id"
              type="button"
              :class="{ active: editorTool === tool.id }"
              @click="editorTool = tool.id"
            >
              {{ tool.label }}
            </button>
          </div>

          <button type="button" class="save-button" :disabled="sceneSaving" @click="saveScene">
            {{ sceneSaving ? '保存中…' : '保存场景' }}
          </button>
        </div>

        <SimulationMap
          :base-image-url="baseImageUrl"
          :blocked-cells="blockedCells"
          :path="plannedPath"
          :waypoints="plannedWaypoints"
          :robot="robot"
          :tool="editorTool"
          :scene-version="sceneVersion"
          @paint-cells="handlePaintCells"
          @set-goal="handleGoal"
        />

        <div class="map-feedback">
          <span>25×25 网格 · 场景 v{{ sceneVersion }}</span>
          <span v-if="sceneDirty" class="dirty">有未保存修改</span>
          <span v-else class="saved">已保存</span>
        </div>

        <div class="legend" aria-label="地图图例">
          <span><i class="legend-base"></i>底图</span>
          <span><i class="legend-robot"></i>机器人</span>
          <span><i class="legend-obstacle"></i>障碍物</span>
          <span><i class="legend-path"></i>A* 路径</span>
          <span><i class="legend-goal"></i>目标点</span>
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

        <section class="route-card">
          <div class="route-heading">
            <span>路径规划</span>
            <button v-if="hasRoute" type="button" @click="clearRoute">清除</button>
          </div>
          <p v-if="routeMessage" class="route-message" :class="{ warning: routeUnreachable }">
            {{ routeMessage }}
          </p>
          <p v-else class="route-message">选择“设目标”后点击地图生成 A* 路径。</p>
        </section>

        <div class="d-pad" aria-label="机器人方向控制">
          <button type="button" :disabled="isMoving" @click="move(0, -20)">↑ 向上</button>
          <div>
            <button type="button" :disabled="isMoving" @click="move(-20, 0)">← 向左</button>
            <button type="button" :disabled="isMoving" @click="move(20, 0)">向右 →</button>
          </div>
          <button type="button" :disabled="isMoving" @click="move(0, 20)">↓ 向下</button>
        </div>

        <p class="connection" :class="{ error }">
          {{ error || sceneError || fileError || '已连接后端，状态每秒自动刷新' }}
        </p>
      </aside>
    </section>
  </main>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, onUnmounted, ref } from 'vue'
import { storeToRefs } from 'pinia'

import SimulationMap from '../components/map/SimulationMap.vue'
import { useSceneStore } from '../stores/scene'
import { useSimulationStore } from '../stores/simulation'

const simulation = useSimulationStore()
const scene = useSceneStore()
const {
  robot,
  error,
  isMoving,
  directionLabel,
  statusLabel,
} = storeToRefs(simulation)
const {
  blockedCells,
  sceneVersion,
  sceneDirty,
  sceneSaving,
  sceneError,
  plannedPath,
  plannedWaypoints,
  pathResult,
} = storeToRefs(scene)

const tools = [
  { id: 'brush', label: '画笔' },
  { id: 'rectangle', label: '框选' },
  { id: 'eraser', label: '橡皮' },
  { id: 'goal', label: '设目标' },
]
const editorTool = ref('brush')
const baseImageUrl = ref('')
const fileError = ref('')
const goal = ref(null)
let timer = null

const hasRoute = computed(() => Boolean(pathResult.value))
const routeUnreachable = computed(
  () => pathResult.value && !pathResult.value.reachable,
)
const routeMessage = computed(() => {
  if (!pathResult.value) return ''
  if (pathResult.value.reachable) {
    return `可通行，预计 ${pathResult.value.distance} 像素，经过 ${pathResult.value.grid_path.length} 个网格；障碍安全膨胀 ${pathResult.value.clearance_cells} 格。`
  }
  const reasons = {
    start_blocked: '起点位于障碍物中，无法规划。',
    goal_blocked: '目标点位于障碍物中，请重新选择。',
    no_path: '目标不可达，请调整场景或目标点。',
  }
  return reasons[pathResult.value.reason] || '当前路线规划失败。'
})

const requestRoute = async () => {
  if (!goal.value) return
  await scene.planPath({ x: robot.value.x, y: robot.value.y }, goal.value)
}

const move = async (dx, dy) => {
  await simulation.move(dx, dy)
  if (goal.value) await requestRoute()
}

const handlePaintCells = ({ cells, blocked }) => {
  scene.setCells(cells, blocked)
  if (goal.value) {
    scene.clearPath()
    goal.value = null
  }
}

const handleGoal = async (point) => {
  goal.value = point
  await requestRoute()
}

const saveScene = async () => {
  const saved = await scene.saveScene()
  if (saved && goal.value) await requestRoute()
}

const clearRoute = () => {
  goal.value = null
  scene.clearPath()
}

const handleBaseImage = (event) => {
  const file = event.target.files?.[0]
  fileError.value = ''
  if (!file) return
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) {
    fileError.value = '底图仅支持 PNG、JPEG 或 WebP。'
    event.target.value = ''
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    fileError.value = '底图不能超过 8 MB。'
    event.target.value = ''
    return
  }
  if (baseImageUrl.value) URL.revokeObjectURL(baseImageUrl.value)
  baseImageUrl.value = URL.createObjectURL(file)
  event.target.value = ''
}

onMounted(() => {
  simulation.refreshStatus()
  scene.loadScene()
  timer = window.setInterval(() => {
    simulation.refreshStatus()
  }, 1000)
})

onUnmounted(() => {
  window.clearInterval(timer)
})

onBeforeUnmount(() => {
  if (baseImageUrl.value) URL.revokeObjectURL(baseImageUrl.value)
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

.role-nav {
  display: inline-flex;
  gap: 4px;
  margin-bottom: 18px;
  padding: 4px;
  border: 1px solid rgba(36, 55, 70, 0.12);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
  font-size: 13px;
}

.role-nav span,
.role-nav a {
  padding: 7px 12px;
  border-radius: 999px;
  color: #607484;
  text-decoration: none;
}

.role-nav span.active {
  color: #0f766e;
  background: #ccfbf1;
  font-weight: 700;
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

.map-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-bottom: 1px solid #e5eaf0;
  background: #fff;
}

.upload-button,
.map-toolbar button {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 7px 11px;
  border: 1px solid #cfd9e1;
  border-radius: 8px;
  color: #344b59;
  background: #fff;
  font-size: 12px;
  font-weight: 650;
  cursor: pointer;
}

.upload-button input {
  display: none;
}

.tool-group {
  display: flex;
  gap: 5px;
}

.map-toolbar button.active {
  border-color: #0f9f90;
  color: #0f766e;
  background: #ccfbf1;
}

.map-toolbar .save-button {
  margin-left: auto;
  border-color: #0f766e;
  color: #fff;
  background: #0f766e;
}

.map-toolbar .save-button:disabled {
  cursor: wait;
  opacity: 0.55;
}

.map-feedback {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 16px;
  border-top: 1px solid #e5eaf0;
  color: #738696;
  font-size: 11px;
}

.map-feedback .dirty {
  color: #b45309;
  font-weight: 700;
}

.map-feedback .saved {
  color: #0f766e;
  font-weight: 700;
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

.legend-base {
  border: 1px solid #4b5563;
  background:
    linear-gradient(135deg, rgba(107, 114, 128, 0.75), rgba(229, 231, 235, 0.4));
}

.legend-obstacle {
  background: rgba(239, 68, 68, 0.55);
}

.legend-path {
  height: 3px !important;
  border-radius: 999px !important;
  background: #2563eb;
}

.legend-goal {
  border: 2px solid #f97316;
  border-radius: 50% !important;
  background: #fff7ed;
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

.route-card {
  margin-top: 18px;
  padding: 13px 14px;
  border: 1px solid #dbe5ec;
  border-radius: 12px;
  background: #f8fbfc;
}

.route-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #526675;
  font-size: 12px;
  font-weight: 700;
}

.route-heading button {
  padding: 2px 7px;
  border: 0;
  color: #0f766e;
  background: transparent;
  font-size: 11px;
  cursor: pointer;
}

.route-message {
  margin: 8px 0 0;
  color: #5c7080;
  font-size: 12px;
  line-height: 1.55;
}

.route-message.warning {
  color: #b42318;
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
