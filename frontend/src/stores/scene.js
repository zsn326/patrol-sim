import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '../api/client'
import { updateCellSet } from '../utils/grid'

export const useSceneStore = defineStore('scene', () => {
  const sceneId = ref('default-site')
  const sceneName = ref('默认厂区')
  const sceneVersion = ref(0)
  const blockedCells = ref([])
  const sceneDirty = ref(false)
  const sceneSaving = ref(false)
  const sceneLoading = ref(false)
  const sceneError = ref('')
  const pathResult = ref(null)

  const plannedPath = computed(() => pathResult.value?.path || [])
  const plannedWaypoints = computed(() => pathResult.value?.waypoints || [])

  const applyScene = (payload) => {
    sceneId.value = payload.scene_id
    sceneName.value = payload.name
    sceneVersion.value = payload.version
    blockedCells.value = [...payload.blocked_cells]
    sceneDirty.value = false
  }

  const loadScene = async () => {
    sceneLoading.value = true
    sceneError.value = ''
    try {
      const payload = await api.getScene()
      applyScene(payload)
      return payload
    } catch (err) {
      sceneError.value = `场景加载失败：${err.message}`
      return null
    } finally {
      sceneLoading.value = false
    }
  }

  const setCells = (cells, blocked) => {
    blockedCells.value = updateCellSet(blockedCells.value, cells, blocked)
    sceneDirty.value = true
  }

  const saveScene = async () => {
    sceneSaving.value = true
    sceneError.value = ''
    try {
      const response = await api.saveScene({
        name: sceneName.value,
        blocked_cells: blockedCells.value,
        expected_version: sceneVersion.value,
      })
      applyScene(response.scene)
      return response
    } catch (err) {
      sceneError.value = `场景保存失败：${err.message}`
      return null
    } finally {
      sceneSaving.value = false
    }
  }

  const planPath = async (start, goal) => {
    sceneError.value = ''
    try {
      const payload = await api.planPath(start, goal)
      pathResult.value = payload
      return payload
    } catch (err) {
      pathResult.value = null
      sceneError.value = `路径规划失败：${err.message}`
      return null
    }
  }

  const clearPath = () => {
    pathResult.value = null
  }

  const setPathResult = (result) => {
    pathResult.value = result
  }

  return {
    sceneId,
    sceneName,
    sceneVersion,
    blockedCells,
    sceneDirty,
    sceneSaving,
    sceneLoading,
    sceneError,
    pathResult,
    plannedPath,
    plannedWaypoints,
    loadScene,
    setCells,
    saveScene,
    planPath,
    clearPath,
    setPathResult,
  }
})
