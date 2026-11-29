const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api'
).replace(/\/$/, '')

const request = async (path, options = {}) => {
  const response = await fetch(`${API_BASE_URL}${path}`, options)
  let payload = null

  try {
    payload = await response.json()
  } catch {
    payload = null
  }

  if (!response.ok) {
    const detail = payload?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : detail?.message || `请求失败（HTTP ${response.status}）`
    throw new Error(message)
  }

  return payload
}

export const api = {
  getStatus: () => request('/status'),
  move: (dx, dy) =>
    request('/move', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dx, dy }),
    }),
  getScene: () => request('/v2/scene'),
  saveScene: (payload) =>
    request('/v2/scene', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  planPath: (start, goal) =>
    request('/v2/navigation/path', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ start, goal }),
    }),
  getCurrentTask: () => request('/v2/tasks/current'),
  createTask: (waypoints) =>
    request('/v2/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ waypoints }),
    }),
  advanceTask: () =>
    request('/v2/tasks/current/advance', {
      method: 'POST',
    }),
  cancelTask: () =>
    request('/v2/tasks/current/cancel', {
      method: 'POST',
    }),
  recordAnomaly: (description) =>
    request('/v2/tasks/current/anomalies', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ description }),
    }),
  finishTask: () =>
    request('/v2/tasks/current/finish', {
      method: 'POST',
    }),
  generateReport: () =>
    request('/v2/tasks/current/report', {
      method: 'POST',
    }),
  parseAgentCommand: (prompt) =>
    request('/v2/agent/parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
    }),
}
