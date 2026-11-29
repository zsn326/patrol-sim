import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dispatcher',
      component: () => import('../views/DispatcherView.vue'),
      meta: { role: 'dispatcher' },
    },
    {
      path: '/manager',
      name: 'manager',
      component: () => import('../views/ManagerDashboard.vue'),
      meta: { role: 'manager' },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

export default router
