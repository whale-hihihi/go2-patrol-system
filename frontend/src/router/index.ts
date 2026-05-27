import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', name: 'Dashboard', component: () => import('@/views/DashboardView.vue') },
      { path: 'map', name: 'Map', component: () => import('@/views/MapView.vue') },
      { path: 'patrols', name: 'Patrols', component: () => import('@/views/PatrolView.vue') },
      { path: 'threats', name: 'Threats', component: () => import('@/views/ThreatsView.vue') },
      { path: 'dogs', name: 'Dogs', component: () => import('@/views/DogListView.vue') },
      { path: 'dogs/:id', name: 'DogDetail', component: () => import('@/views/DogDetailView.vue'), props: true },
      { path: 'video', name: 'Video', component: () => import('@/views/VideoView.vue') },
      { path: 'settings', name: 'Settings', component: () => import('@/views/SettingsView.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth !== false && !auth.isAuthenticated) {
    return { name: 'Login' }
  }
  if (to.name === 'Login' && auth.isAuthenticated) {
    return { name: 'Dashboard' }
  }
})

export default router
