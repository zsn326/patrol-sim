<template>
  <div class="map-stack">
    <!-- Layer 1: uploaded plant or campus image, rendered at reduced opacity. -->
    <canvas
      ref="baseLayer"
      class="map-layer"
      width="500"
      height="500"
      aria-hidden="true"
    />

    <!-- Layer 2: editable 25 × 25 occupancy grid and blocked cells. -->
    <canvas
      ref="sceneLayer"
      class="map-layer"
      width="500"
      height="500"
      aria-hidden="true"
    />

    <!-- Layer 3: A* route and inspection waypoints. -->
    <canvas
      ref="navigationLayer"
      class="map-layer"
      width="500"
      height="500"
      aria-hidden="true"
    />

    <!-- Layer 4: robot marker and heading. -->
    <canvas
      ref="robotLayer"
      class="map-layer"
      width="500"
      height="500"
      aria-hidden="true"
    />

    <!-- Layer 5: pointer input and transient rectangle-selection preview. -->
    <canvas
      ref="interactionLayer"
      class="map-layer interaction-layer"
      width="500"
      height="500"
      role="application"
      aria-label="巡检地图编辑区域"
      @pointerdown="handlePointerDown"
      @pointermove="handlePointerMove"
      @pointerup="handlePointerUp"
      @pointercancel="cancelPointer"
    />

    <span class="layer-badge">25×25 GRID · v{{ sceneVersion }}</span>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'

import {
  CELL_SIZE,
  GRID_HEIGHT,
  GRID_WIDTH,
  MAP_SIZE,
  cellsInRectangle,
  cellsBetween,
  pointToCellIndex,
} from '../../utils/grid'

const props = defineProps({
  baseImageUrl: { type: String, default: '' },
  blockedCells: { type: Array, default: () => [] },
  path: { type: Array, default: () => [] },
  waypoints: { type: Array, default: () => [] },
  robot: { type: Object, required: true },
  tool: { type: String, default: 'brush' },
  sceneVersion: { type: Number, default: 0 },
})

const emit = defineEmits(['paint-cells', 'set-goal'])

const baseLayer = ref(null)
const sceneLayer = ref(null)
const navigationLayer = ref(null)
const robotLayer = ref(null)
const interactionLayer = ref(null)
const baseImage = ref(null)
let drawing = false
let rectangleStart = null
let lastPaintedCell = null

const contextFor = (canvasRef) => canvasRef.value?.getContext('2d') || null

const drawBaseMap = () => {
  const context = contextFor(baseLayer)
  if (!context) return
  context.clearRect(0, 0, MAP_SIZE, MAP_SIZE)
  if (!baseImage.value) return

  const scale = Math.min(
    MAP_SIZE / baseImage.value.naturalWidth,
    MAP_SIZE / baseImage.value.naturalHeight,
  )
  const width = baseImage.value.naturalWidth * scale
  const height = baseImage.value.naturalHeight * scale
  const x = (MAP_SIZE - width) / 2
  const y = (MAP_SIZE - height) / 2

  context.save()
  context.globalAlpha = 0.42
  context.drawImage(baseImage.value, x, y, width, height)
  context.restore()
}

const drawScene = () => {
  const context = contextFor(sceneLayer)
  if (!context) return
  context.clearRect(0, 0, MAP_SIZE, MAP_SIZE)

  context.strokeStyle = 'rgba(92, 112, 128, 0.2)'
  context.lineWidth = 1
  for (let position = 0; position <= MAP_SIZE; position += CELL_SIZE) {
    context.beginPath()
    context.moveTo(position, 0)
    context.lineTo(position, MAP_SIZE)
    context.stroke()
    context.beginPath()
    context.moveTo(0, position)
    context.lineTo(MAP_SIZE, position)
    context.stroke()
  }

  context.fillStyle = 'rgba(239, 68, 68, 0.5)'
  context.strokeStyle = 'rgba(185, 28, 28, 0.7)'
  for (const cell of props.blockedCells) {
    const row = Math.floor(cell / GRID_WIDTH)
    const column = cell % GRID_WIDTH
    if (row < 0 || row >= GRID_HEIGHT || column < 0 || column >= GRID_WIDTH) continue
    context.fillRect(
      column * CELL_SIZE,
      row * CELL_SIZE,
      CELL_SIZE,
      CELL_SIZE,
    )
    context.strokeRect(
      column * CELL_SIZE + 0.5,
      row * CELL_SIZE + 0.5,
      CELL_SIZE - 1,
      CELL_SIZE - 1,
    )
  }

  context.strokeStyle = '#243746'
  context.lineWidth = 3
  context.strokeRect(1.5, 1.5, MAP_SIZE - 3, MAP_SIZE - 3)
}

const drawNavigation = () => {
  const context = contextFor(navigationLayer)
  if (!context) return
  context.clearRect(0, 0, MAP_SIZE, MAP_SIZE)

  if (props.path.length > 1) {
    context.beginPath()
    context.moveTo(props.path[0].x, props.path[0].y)
    for (const point of props.path.slice(1)) {
      context.lineTo(point.x, point.y)
    }
    context.strokeStyle = 'rgba(37, 99, 235, 0.2)'
    context.lineWidth = 9
    context.lineCap = 'round'
    context.lineJoin = 'round'
    context.stroke()

    context.beginPath()
    context.moveTo(props.path[0].x, props.path[0].y)
    for (const point of props.path.slice(1)) {
      context.lineTo(point.x, point.y)
    }
    context.setLineDash([9, 7])
    context.strokeStyle = '#2563eb'
    context.lineWidth = 3.5
    context.stroke()
    context.setLineDash([])
  }

  for (const waypoint of props.waypoints) {
    context.beginPath()
    context.arc(waypoint.x, waypoint.y, 10, 0, Math.PI * 2)
    context.fillStyle = '#fff7ed'
    context.fill()
    context.strokeStyle = '#f97316'
    context.lineWidth = 3
    context.stroke()

    context.beginPath()
    context.moveTo(waypoint.x - 5, waypoint.y)
    context.lineTo(waypoint.x + 5, waypoint.y)
    context.moveTo(waypoint.x, waypoint.y - 5)
    context.lineTo(waypoint.x, waypoint.y + 5)
    context.strokeStyle = '#ea580c'
    context.lineWidth = 2
    context.stroke()
  }
}

const drawRobot = () => {
  const context = contextFor(robotLayer)
  if (!context) return
  context.clearRect(0, 0, MAP_SIZE, MAP_SIZE)

  const heading = ((props.robot.heading ?? 0) * Math.PI) / 180
  const tipX = props.robot.x + Math.cos(heading) * 28
  const tipY = props.robot.y + Math.sin(heading) * 28

  context.beginPath()
  context.moveTo(props.robot.x, props.robot.y)
  context.lineTo(tipX, tipY)
  context.strokeStyle = '#0f766e'
  context.lineWidth = 5
  context.lineCap = 'round'
  context.stroke()

  context.beginPath()
  context.arc(props.robot.x, props.robot.y, 15, 0, Math.PI * 2)
  context.fillStyle = '#14b8a6'
  context.fill()
  context.strokeStyle = '#0f766e'
  context.lineWidth = 3
  context.stroke()
}

const redrawAll = () => {
  drawBaseMap()
  drawScene()
  drawNavigation()
  drawRobot()
}

const loadBaseImage = () => {
  baseImage.value = null
  drawBaseMap()
  if (!props.baseImageUrl) return

  const image = new Image()
  image.onload = () => {
    baseImage.value = image
    drawBaseMap()
  }
  image.src = props.baseImageUrl
}

const eventPoint = (event) => {
  const bounds = interactionLayer.value.getBoundingClientRect()
  return {
    x: Math.round(
      Math.max(0, Math.min(bounds.width, event.clientX - bounds.left)) *
        (MAP_SIZE / bounds.width),
    ),
    y: Math.round(
      Math.max(0, Math.min(bounds.height, event.clientY - bounds.top)) *
        (MAP_SIZE / bounds.height),
    ),
  }
}

const paintCell = (point, blocked) => {
  const cell = pointToCellIndex(point)
  if (cell === lastPaintedCell) return
  const cells =
    lastPaintedCell === null ? [cell] : cellsBetween(lastPaintedCell, cell)
  lastPaintedCell = cell
  emit('paint-cells', { cells, blocked })
}

const drawRectanglePreview = (start, end) => {
  const context = contextFor(interactionLayer)
  if (!context) return
  context.clearRect(0, 0, MAP_SIZE, MAP_SIZE)
  context.fillStyle = 'rgba(239, 68, 68, 0.15)'
  context.strokeStyle = '#dc2626'
  context.lineWidth = 2
  context.setLineDash([5, 4])
  const x = Math.min(start.x, end.x)
  const y = Math.min(start.y, end.y)
  context.fillRect(x, y, Math.abs(end.x - start.x), Math.abs(end.y - start.y))
  context.strokeRect(x, y, Math.abs(end.x - start.x), Math.abs(end.y - start.y))
  context.setLineDash([])
}

const handlePointerDown = (event) => {
  if (event.button !== 0) return
  const point = eventPoint(event)
  interactionLayer.value.setPointerCapture(event.pointerId)

  if (props.tool === 'goal') {
    emit('set-goal', point)
    return
  }
  if (props.tool === 'rectangle') {
    rectangleStart = point
    drawRectanglePreview(point, point)
    return
  }

  drawing = true
  lastPaintedCell = null
  paintCell(point, props.tool !== 'eraser')
}

const handlePointerMove = (event) => {
  const point = eventPoint(event)
  if (rectangleStart) {
    drawRectanglePreview(rectangleStart, point)
    return
  }
  if (!drawing) return
  paintCell(point, props.tool !== 'eraser')
}

const handlePointerUp = (event) => {
  const point = eventPoint(event)
  if (rectangleStart) {
    emit('paint-cells', {
      cells: cellsInRectangle(rectangleStart, point),
      blocked: true,
    })
    rectangleStart = null
    contextFor(interactionLayer)?.clearRect(0, 0, MAP_SIZE, MAP_SIZE)
  }
  drawing = false
  lastPaintedCell = null
  if (interactionLayer.value?.hasPointerCapture(event.pointerId)) {
    interactionLayer.value.releasePointerCapture(event.pointerId)
  }
}

const cancelPointer = (event) => {
  drawing = false
  rectangleStart = null
  lastPaintedCell = null
  contextFor(interactionLayer)?.clearRect(0, 0, MAP_SIZE, MAP_SIZE)
  if (interactionLayer.value?.hasPointerCapture(event.pointerId)) {
    interactionLayer.value.releasePointerCapture(event.pointerId)
  }
}

watch(() => props.baseImageUrl, loadBaseImage, { immediate: true })
watch(() => props.blockedCells, drawScene, { deep: true })
watch(() => props.path, drawNavigation, { deep: true })
watch(() => props.waypoints, drawNavigation, { deep: true })
watch(() => props.robot, drawRobot, { deep: true })

onMounted(redrawAll)
</script>

<style scoped>
.map-stack {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  overflow: hidden;
  background: #f7f9fb;
}

.map-layer {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
}

.interaction-layer {
  z-index: 5;
  cursor: crosshair;
  touch-action: none;
}

.layer-badge {
  position: absolute;
  z-index: 6;
  right: 12px;
  bottom: 10px;
  padding: 4px 8px;
  border-radius: 999px;
  color: #526675;
  background: rgba(255, 255, 255, 0.82);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.05em;
  pointer-events: none;
}
</style>
