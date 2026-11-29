import { ref } from 'vue'
import { defineStore } from 'pinia'

const allowedRoles = new Set(['dispatcher', 'manager'])
const storedRole = window.localStorage.getItem('patrol-sim-role')

export const useSessionStore = defineStore('session', () => {
  const role = ref(allowedRoles.has(storedRole) ? storedRole : 'dispatcher')

  const setRole = (nextRole) => {
    if (!allowedRoles.has(nextRole)) {
      throw new Error(`Unknown role: ${nextRole}`)
    }
    role.value = nextRole
    window.localStorage.setItem('patrol-sim-role', nextRole)
  }

  return { role, setRole }
})
