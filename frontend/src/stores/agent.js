import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '../api/client'
import { useTaskStore } from './task'

export const useAgentStore = defineStore('agent', () => {
  const taskStore = useTaskStore()
  const planLoading = ref(false)
  const planError = ref('')
  const planResult = ref(null)
  const reportLoading = ref(false)
  const reportError = ref('')
  const report = ref(null)
  const reportOpen = ref(false)

  const sourceLabel = computed(() => {
    if (planResult.value?.source === 'deepseek') return 'DeepSeek 解析'
    if (planResult.value?.source === 'rule') return '规则降级'
    return ''
  })

  const parseCommand = async (prompt) => {
    planLoading.value = true
    planError.value = ''
    try {
      const result = await api.parseAgentCommand(prompt)
      planResult.value = result
      return result
    } catch (err) {
      planError.value =
        err.message === 'agent_parse_failed'
          ? '无法识别方向或坐标，请尝试“检查右上角”。'
          : `AI 解析失败：${err.message}`
      return null
    } finally {
      planLoading.value = false
    }
  }

  const generateReport = async () => {
    if (!taskStore.currentTask) return null
    reportLoading.value = true
    reportError.value = ''
    try {
      const result = await api.generateReport()
      report.value = result
      reportOpen.value = true
      return result
    } catch (err) {
      reportError.value = `日报生成失败：${err.message}`
      return null
    } finally {
      reportLoading.value = false
    }
  }

  const finishAndReport = async () => {
    const finished = await taskStore.finishTask()
    if (!finished) return null
    return generateReport()
  }

  const closeReport = () => {
    reportOpen.value = false
  }

  return {
    planLoading,
    planError,
    planResult,
    sourceLabel,
    reportLoading,
    reportError,
    report,
    reportOpen,
    parseCommand,
    generateReport,
    finishAndReport,
    closeReport,
  }
})
