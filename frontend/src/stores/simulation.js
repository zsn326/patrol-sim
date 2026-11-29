import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '../api/client'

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

export const useSimulationStore = defineStore('simulation', () => {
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

  const directionLabel = computed(
    () => DIRECTION_LABELS[robot.value.direction] || robot.value.direction,
  )
  const statusLabel = computed(
    () => STATUS_LABELS[robot.value.status] || robot.value.status,
  )

  const refreshStatus = async () => {
    try {
      const data = await api.getStatus()
      robot.value = data.robot
      obstacles.value = data.obstacles || []
      error.value = ''
      return data
    } catch (err) {
      error.value = `后端未连接：${err.message}`
      console.error(error.value, err)
      return null
    }
  }

  const move = async (dx, dy) => {
    isMoving.value = true
    try {
      const data = await api.move(dx, dy)
      robot.value = data.robot
      error.value = ''
      return data
    } catch (err) {
      error.value = `通信失败：${err.message}`
      console.error(error.value, err)
      return null
    } finally {
      isMoving.value = false
    }
  }

  const setRobot = (nextRobot) => {
    robot.value = { ...nextRobot }
  }

  return {
    robot,
    obstacles,
    error,
    isMoving,
    directionLabel,
    statusLabel,
    refreshStatus,
    move,
    setRobot,
  }
})
