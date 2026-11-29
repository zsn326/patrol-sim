import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '../api/client'
import { useSimulationStore } from './simulation'

const STATUS_LABELS = {
  moving: '移动中',
  inspecting: '巡检中',
  completed: '已完成',
  blocked: '路径受阻',
  cancelled: '已取消',
  failed: '执行失败',
}

export const useTaskStore = defineStore('task', () => {
  const simulation = useSimulationStore()
  const currentTask = ref(null)
  const taskLoading = ref(false)
  const taskAdvancing = ref(false)
  const taskError = ref('')

  const isTaskActive = computed(() =>
    ['moving', 'inspecting'].includes(currentTask.value?.status),
  )
  const statusLabel = computed(
    () => STATUS_LABELS[currentTask.value?.status] || '暂无任务',
  )
  const progressLabel = computed(() => {
    const task = currentTask.value
    if (!task) return '已到达 0 / 0 个巡检点'
    return `已到达 ${task.completed_waypoints} / ${task.total_waypoints} 个巡检点`
  })

  const applySnapshot = (snapshot) => {
    if (!snapshot) return
    currentTask.value = snapshot
    simulation.setRobot(snapshot.robot)
  }

  const loadCurrent = async () => {
    taskLoading.value = true
    taskError.value = ''
    try {
      const payload = await api.getCurrentTask()
      applySnapshot(payload.task)
      return payload.task
    } catch (err) {
      taskError.value = `任务状态加载失败：${err.message}`
      return null
    } finally {
      taskLoading.value = false
    }
  }

  const startTask = async (waypoints) => {
    taskLoading.value = true
    taskError.value = ''
    try {
      const snapshot = await api.createTask(waypoints)
      applySnapshot(snapshot)
      return snapshot
    } catch (err) {
      taskError.value =
        err.message === 'mission_unreachable'
          ? '任务创建失败：至少一个巡检点不可达。'
          : err.message === 'an active task already exists'
            ? '任务创建失败：已有任务正在执行。'
            : `任务创建失败：${err.message}`
      return null
    } finally {
      taskLoading.value = false
    }
  }

  const advanceTask = async () => {
    if (!isTaskActive.value || taskAdvancing.value) return currentTask.value
    taskAdvancing.value = true
    try {
      const snapshot = await api.advanceTask()
      applySnapshot(snapshot)
      return snapshot
    } catch (err) {
      taskError.value = `任务推进失败：${err.message}`
      return null
    } finally {
      taskAdvancing.value = false
    }
  }

  const cancelTask = async () => {
    if (!currentTask.value) return null
    taskError.value = ''
    try {
      const snapshot = await api.cancelTask()
      applySnapshot(snapshot)
      return snapshot
    } catch (err) {
      taskError.value = `任务取消失败：${err.message}`
      return null
    }
  }

  const recordAnomaly = async (description) => {
    if (!currentTask.value) return null
    taskError.value = ''
    try {
      const snapshot = await api.recordAnomaly(description)
      applySnapshot(snapshot)
      return snapshot
    } catch (err) {
      taskError.value = `异常记录失败：${err.message}`
      return null
    }
  }

  const finishTask = async () => {
    if (!currentTask.value) return null
    taskLoading.value = true
    taskError.value = ''
    try {
      const snapshot = await api.finishTask()
      applySnapshot(snapshot)
      return snapshot
    } catch (err) {
      taskError.value = `任务结束失败：${err.message}`
      return null
    } finally {
      taskLoading.value = false
    }
  }

  return {
    currentTask,
    taskLoading,
    taskAdvancing,
    taskError,
    isTaskActive,
    statusLabel,
    progressLabel,
    applySnapshot,
    loadCurrent,
    startTask,
    advanceTask,
    cancelTask,
    recordAnomaly,
    finishTask,
  }
})
