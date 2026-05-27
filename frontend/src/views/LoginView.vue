<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useWsStore } from '@/stores/websocket'

const router = useRouter()
const auth = useAuthStore()
const ws = useWsStore()

const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleLogin() {
  error.value = ''
  loading.value = true
  const ok = await auth.login(username.value, password.value)
  loading.value = false
  if (ok) {
    ws.connect()
    router.push('/')
  } else {
    error.value = '认证失败: 用户名或密码错误'
  }
}
</script>

<template>
  <div class="min-h-screen bg-bg-primary flex items-center justify-center relative overflow-hidden">
    <!-- Background grid -->
    <div class="absolute inset-0 opacity-[0.03]"
      style="background-image: linear-gradient(var(--color-accent-cyan) 1px, transparent 1px), linear-gradient(90deg, var(--color-accent-cyan) 1px, transparent 1px); background-size: 40px 40px;">
    </div>

    <!-- Ambient glow -->
    <div class="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] rounded-full opacity-[0.04]"
      style="background: radial-gradient(circle, var(--color-accent-cyan), transparent 70%);">
    </div>

    <div class="relative z-10 w-full max-w-md px-6">
      <!-- Logo area -->
      <div class="text-center mb-10">
        <div class="inline-flex items-center justify-center w-16 h-16 border border-accent-cyan/20 bg-accent-cyan/5 mb-4">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" class="text-accent-cyan">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
          </svg>
        </div>
        <h1 class="text-2xl font-bold tracking-[0.2em] text-accent-cyan glow-cyan mb-1">GO2 C4ISR</h1>
        <p class="text-xs text-text-muted tracking-[0.3em] font-mono uppercase">Tactical Command System</p>
      </div>

      <!-- Login form -->
      <div class="panel corner-marks">
        <div class="panel-header">
          <span>身份认证</span>
          <span class="text-text-muted font-mono text-[10px]">AUTH v2.1</span>
        </div>
        <div class="panel-body space-y-5">
          <form @submit.prevent="handleLogin" class="space-y-4">
            <div>
              <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase font-medium">操作员代号</label>
              <input
                v-model="username"
                type="text"
                class="input-tactical"
                placeholder="OPERATOR ID"
                autocomplete="username"
                required
              />
            </div>
            <div>
              <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase font-medium">访问密钥</label>
              <input
                v-model="password"
                type="password"
                class="input-tactical"
                placeholder="ACCESS KEY"
                autocomplete="current-password"
                required
              />
            </div>

            <div v-if="error" class="text-accent-red text-xs font-mono border border-accent-red/20 bg-accent-red/5 px-3 py-2">
              {{ error }}
            </div>

            <button
              type="submit"
              class="btn-tactical primary w-full justify-center py-3"
              :disabled="loading"
            >
              <svg v-if="loading" class="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" opacity="0.3"/>
                <path d="M12 2a10 10 0 019.95 9" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
              </svg>
              {{ loading ? 'VERIFYING...' : '进入系统' }}
            </button>
          </form>

          <div class="flex items-center justify-between text-[10px] text-text-muted font-mono pt-2 border-t border-border">
            <span>SECURITY LEVEL: CONFIDENTIAL</span>
            <span class="flex items-center gap-1">
              <span class="status-dot online"></span>
              SYSTEM ONLINE
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
