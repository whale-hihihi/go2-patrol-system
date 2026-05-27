<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useWsStore } from '@/stores/websocket'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const ws = useWsStore()
const sidebarCollapsed = ref(false)

const navItems = [
  { path: '/', icon: 'dashboard', label: '态势总览' },
  { path: '/map', icon: 'map', label: '地图监控' },
  { path: '/patrols', icon: 'patrol', label: '巡逻任务' },
  { path: '/threats', icon: 'threat', label: '威胁告警' },
  { path: '/dogs', icon: 'dogs', label: '机器狗' },
  { path: '/video', icon: 'video', label: '视频监控' },
  { path: '/settings', icon: 'settings', label: '系统设置' },
]

const now = ref(new Date())
setInterval(() => { now.value = new Date() }, 1000)

function handleLogout() {
  ws.disconnect()
  auth.logout()
  router.push('/login')
}

function isActive(path: string) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}
</script>

<template>
  <div class="flex h-screen overflow-hidden bg-bg-primary">
    <!-- Sidebar -->
    <aside
      class="flex flex-col border-r border-border bg-bg-secondary transition-all duration-200 relative scan-lines"
      :class="sidebarCollapsed ? 'w-16' : 'w-56'"
    >
      <!-- Logo -->
      <div class="flex items-center gap-3 px-4 h-14 border-b border-border shrink-0">
        <div class="w-8 h-8 rounded-sm bg-accent-cyan/10 border border-accent-cyan/30 flex items-center justify-center">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="text-accent-cyan">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
          </svg>
        </div>
        <transition name="fade">
          <div v-if="!sidebarCollapsed" class="overflow-hidden">
            <div class="text-sm font-bold tracking-widest text-accent-cyan glow-cyan whitespace-nowrap">GO2 C4ISR</div>
            <div class="text-[10px] text-text-muted tracking-wider font-mono">TACTICAL COMMAND</div>
          </div>
        </transition>
      </div>

      <!-- Nav items -->
      <nav class="flex-1 py-3 space-y-1 px-2 overflow-y-auto">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="flex items-center gap-3 px-3 py-2.5 text-sm transition-all duration-150 group relative"
          :class="[
            isActive(item.path)
              ? 'text-accent-cyan bg-accent-cyan/5 before:absolute before:left-0 before:top-1 before:bottom-1 before:w-[2px] before:bg-accent-cyan'
              : 'text-text-secondary hover:text-text-primary hover:bg-bg-card'
          ]"
        >
          <!-- Icons -->
          <span class="w-5 h-5 flex items-center justify-center shrink-0">
            <!-- dashboard -->
            <svg v-if="item.icon==='dashboard'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>
            </svg>
            <!-- map -->
            <svg v-else-if="item.icon==='map'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"/><line x1="8" y1="2" x2="8" y2="18"/><line x1="16" y1="6" x2="16" y2="22"/>
            </svg>
            <!-- patrol -->
            <svg v-else-if="item.icon==='patrol'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              <polyline points="9 12 11 14 15 10"/>
            </svg>
            <!-- threat -->
            <svg v-else-if="item.icon==='threat'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
            <!-- dogs -->
            <svg v-else-if="item.icon==='dogs'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="3"/><path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83"/>
            </svg>
            <!-- video -->
            <svg v-else-if="item.icon==='video'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>
            </svg>
            <!-- settings -->
            <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 010 2.83 2 2 0 01-2.83 0l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06A1.65 1.65 0 004.68 15a1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06A1.65 1.65 0 009 4.68a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06A1.65 1.65 0 0019.4 9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/>
            </svg>
          </span>
          <span v-if="!sidebarCollapsed" class="whitespace-nowrap font-medium tracking-wide">{{ item.label }}</span>
        </router-link>
      </nav>

      <!-- Collapse toggle -->
      <button
        class="flex items-center justify-center h-10 border-t border-border text-text-muted hover:text-accent-cyan transition-colors"
        @click="sidebarCollapsed = !sidebarCollapsed"
      >
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
          :class="sidebarCollapsed ? 'rotate-180' : ''" class="transition-transform">
          <polyline points="15 18 9 12 15 6"/>
        </svg>
      </button>
    </aside>

    <!-- Main area -->
    <div class="flex-1 flex flex-col overflow-hidden">
      <!-- Top bar -->
      <header class="h-12 border-b border-border bg-bg-secondary flex items-center justify-between px-5 shrink-0">
        <div class="flex items-center gap-4">
          <div class="flex items-center gap-2">
            <span class="status-dot" :class="ws.connected ? 'online' : 'offline'"></span>
            <span class="text-xs font-mono text-text-secondary">
              {{ ws.connected ? 'DDS LINK ACTIVE' : 'LINK DOWN' }}
            </span>
          </div>
        </div>
        <div class="flex items-center gap-6">
          <div class="font-mono text-xs text-text-secondary tracking-wider">
            {{ now.toLocaleString('zh-CN', { hour12: false }) }}
          </div>
          <div class="flex items-center gap-2 text-xs text-text-secondary">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/>
            </svg>
            <span class="font-medium">{{ auth.user?.username || '--' }}</span>
          </div>
          <button
            @click="handleLogout"
            class="text-text-muted hover:text-accent-red transition-colors text-xs font-medium tracking-wider uppercase"
          >
            登出
          </button>
        </div>
      </header>

      <!-- Page content -->
      <main class="flex-1 overflow-auto p-5">
        <router-view />
      </main>
    </div>
  </div>
</template>
