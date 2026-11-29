import { onBeforeUnmount, ref, watch } from 'vue'

import { interpolateRobot } from '../utils/animation'

const SEGMENT_DURATION_MS = 360
const INSPECTION_DWELL_MS = 420

export const useTaskAnimation = (taskStore, simulationStore) => {
  const displayedRobot = ref({ ...simulationStore.robot })
  let generation = 0
  let initializedTaskId = null

  const stop = () => {
    generation += 1
  }

  const wait = (duration, token) =>
    new Promise((resolve) => {
      window.setTimeout(() => resolve(token === generation), duration)
    })

  const animateSegment = (from, to, token) =>
    new Promise((resolve) => {
      const startedAt = performance.now()

      const frame = (now) => {
        if (token !== generation) {
          resolve(false)
          return
        }
        const progress = Math.min(1, (now - startedAt) / SEGMENT_DURATION_MS)
        displayedRobot.value = interpolateRobot(from, to, progress)
        if (progress < 1) {
          window.requestAnimationFrame(frame)
        } else {
          displayedRobot.value = {
            ...displayedRobot.value,
            x: to.x,
            y: to.y,
          }
          resolve(true)
        }
      }

      window.requestAnimationFrame(frame)
    })

  const runTask = async (initialTask) => {
    const token = generation
    if (initialTask.task_id !== initializedTaskId) {
      initializedTaskId = initialTask.task_id
      displayedRobot.value = { ...initialTask.robot }
    }

    while (token === generation) {
      const task = taskStore.currentTask
      if (!task || task.task_id !== initialTask.task_id) break

      if (task.status === 'moving') {
        const target = task.path[1]
        if (!target) break
        const moved = await animateSegment(
          displayedRobot.value,
          target,
          token,
        )
        if (!moved) break
        const advanced = await taskStore.advanceTask()
        if (!advanced) break
        continue
      }

      if (task.status === 'inspecting') {
        displayedRobot.value = {
          ...displayedRobot.value,
          x: task.robot.x,
          y: task.robot.y,
          heading: task.robot.heading,
          direction: task.robot.direction,
          status: 'inspecting',
        }
        const shouldContinue = await wait(INSPECTION_DWELL_MS, token)
        if (!shouldContinue) break
        const advanced = await taskStore.advanceTask()
        if (!advanced) break
        continue
      }

      displayedRobot.value = { ...task.robot }
      break
    }
  }

  watch(
    () => [
      taskStore.currentTask?.task_id,
      taskStore.currentTask?.route_revision,
    ],
    () => {
      stop()
      const task = taskStore.currentTask
      if (!task) {
        initializedTaskId = null
        displayedRobot.value = { ...simulationStore.robot }
        return
      }
      if (['moving', 'inspecting'].includes(task.status)) {
        void runTask(task)
      } else {
        displayedRobot.value = { ...task.robot }
      }
    },
  )

  watch(
    () => taskStore.currentTask?.status,
    (status) => {
      const task = taskStore.currentTask
      if (task && !['moving', 'inspecting'].includes(status)) {
        stop()
        displayedRobot.value = { ...task.robot }
      }
    },
  )

  watch(
    () => simulationStore.robot,
    (robot) => {
      if (!taskStore.currentTask) displayedRobot.value = { ...robot }
    },
    { deep: true },
  )

  onBeforeUnmount(stop)

  return { displayedRobot }
}
