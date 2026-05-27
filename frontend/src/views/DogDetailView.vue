<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { statusLabel, statusColor } from '@/composables/useDemoData'
import { useWsStore } from '@/stores/websocket'
import { useDogsStore } from '@/stores/dogs'

const props = defineProps<{ id: string }>()
const route = useRoute()
const wsStore = useWsStore()
const dogsStore = useDogsStore()
const dogId = route.params.id as string

const dog = computed(() => {
  return dogsStore.dogs.find(d => d.id === dogId) || { id: dogId, name: '未知设备', status: 'offline' as const, battery: 0, position: { x: 0, y: 0, z: 0 }, orientation: { yaw: 0 }, speed: 0, temperature: 0, ip: '', lastSeen: '' }
})

const sendingCommand = ref(false)
const commandLog = ref<string[]>([])

function sendCommand(cmd: string) {
  sendingCommand.value = true
  wsStore.send({ type: 'command', dog_id: dogId, command: cmd })
  commandLog.value.unshift(`[${new Date().toLocaleTimeString('zh-CN', { hour12: false })}] > ${cmd}`)
  setTimeout(() => { sendingCommand.value = false }, 200)
}

function startMove(cmd: string) {
  sendingCommand.value = true
  wsStore.send({ type: 'command', dog_id: dogId, command: cmd })
}

function stopMove() {
  sendingCommand.value = false
  wsStore.send({ type: 'command', dog_id: dogId, command: 'stop' })
}

// Simulated telemetry data
const telemetryData = ref<{ time: number; speed: number; battery: number }[]>([])
let telemetryTimer: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  telemetryTimer = setInterval(() => {
    const now = Date.now()
    telemetryData.value.push({
      time: now,
      speed: dog.value.speed + Math.random() * 0.1 - 0.05,
      battery: dog.value.battery - Math.random() * 0.01,
    })
    if (telemetryData.value.length > 60) telemetryData.value.shift()
  }, 1000)
})

onUnmounted(() => {
  if (telemetryTimer) clearInterval(telemetryTimer)
})
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <div class="flex items-center gap-4">
        <button @click="$router.push('/dogs')" class="text-text-muted hover:text-accent-cyan transition-colors">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg>
        </button>
        <div>
          <h1 class="text-xl font-bold tracking-widest text-text-primary">{{ dog.name }}</h1>
          <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">UNIT {{ dog.id.toUpperCase() }} CONTROL PANEL</p>
        </div>
      </div>
      <div class="flex items-center gap-3">
        <span class="status-dot" :class="dog.status === 'offline' ? 'offline' : 'online'"></span>
        <span class="text-sm font-mono" :class="statusColor(dog.status)">{{ statusLabel(dog.status) }}</span>
      </div>
    </div>

    <div class="grid grid-cols-3 gap-4">
      <!-- Command panel -->
      <div class="panel corner-marks scan-lines">
        <div class="panel-header">
          <span>运动控制</span>
          <span class="text-[10px] font-mono text-text-muted">MOTION CTRL</span>
        </div>
        <div class="panel-body space-y-3">
          <div class="grid grid-cols-2 gap-2">
            <button @click="sendCommand('recovery_stand')" class="btn-tactical primary justify-center" :disabled="sendingCommand">站起</button>
            <button @click="sendCommand('damp')" class="btn-tactical danger justify-center" :disabled="sendingCommand">放松</button>
            <button @click="sendCommand('balance_stand')" class="btn-tactical justify-center" :disabled="sendingCommand">平衡站</button>
            <button @click="sendCommand('stop')" class="btn-tactical danger justify-center" :disabled="sendingCommand">停止</button>
          </div>
          <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mt-2 mb-1">速度控制 <span class="text-accent-cyan/50">按住移动</span></div>
          <div class="grid grid-cols-3 gap-2">
            <button
              @mousedown="startMove('move_forward')" @mouseup="stopMove" @mouseleave="stopMove"
              @touchstart.prevent="startMove('move_forward')" @touchend="stopMove"
              class="btn-tactical justify-center text-xs !py-2 select-none">前进</button>
            <button
              @mousedown="startMove('move_left')" @mouseup="stopMove" @mouseleave="stopMove"
              @touchstart.prevent="startMove('move_left')" @touchend="stopMove"
              class="btn-tactical justify-center text-xs !py-2 select-none">左移</button>
            <button
              @mousedown="startMove('move_right')" @mouseup="stopMove" @mouseleave="stopMove"
              @touchstart.prevent="startMove('move_right')" @touchend="stopMove"
              class="btn-tactical justify-center text-xs !py-2 select-none">右移</button>
          </div>
          <div class="grid grid-cols-2 gap-2">
            <button
              @mousedown="startMove('rotate_left')" @mouseup="stopMove" @mouseleave="stopMove"
              @touchstart.prevent="startMove('rotate_left')" @touchend="stopMove"
              class="btn-tactical justify-center text-xs !py-2 select-none">左转</button>
            <button
              @mousedown="startMove('rotate_right')" @mouseup="stopMove" @mouseleave="stopMove"
              @touchstart.prevent="startMove('rotate_right')" @touchend="stopMove"
              class="btn-tactical justify-center text-xs !py-2 select-none">右转</button>
          </div>
          <div class="text-[10px] text-text-muted font-mono uppercase tracking-wider mt-2 mb-1">步态切换</div>
          <div class="grid grid-cols-3 gap-2">
            <button @click="sendCommand('gait_walk')" class="btn-tactical justify-center text-xs !py-1.5">走</button>
            <button @click="sendCommand('gait_trot')" class="btn-tactical justify-center text-xs !py-1.5">跑</button>
            <button @click="sendCommand('gait_climb')" class="btn-tactical justify-center text-xs !py-1.5">爬</button>
          </div>
        </div>
      </div>

      <!-- Health panel -->
      <div class="panel corner-marks">
        <div class="panel-header">
          <span>健康监测</span>
          <span class="text-[10px] font-mono text-text-muted">HEALTH MON</span>
        </div>
        <div class="panel-body space-y-4">
          <!-- Battery -->
          <div>
            <div class="flex items-center justify-between text-xs mb-2">
              <span class="text-text-secondary tracking-wider uppercase">电池电量</span>
              <span class="font-mono font-bold" :class="dog.battery > 50 ? 'text-accent-green' : dog.battery > 20 ? 'text-accent-yellow' : 'text-accent-red'">
                {{ dog.battery.toFixed(1) }}%
              </span>
            </div>
            <div class="h-2 bg-bg-primary rounded-full overflow-hidden">
              <div class="h-full rounded-full transition-all duration-1000"
                :class="dog.battery > 50 ? 'bg-accent-green' : dog.battery > 20 ? 'bg-accent-yellow' : 'bg-accent-red'"
                :style="{ width: dog.battery + '%' }"></div>
            </div>
            <div class="flex justify-between text-[10px] font-mono text-text-muted mt-1">
              <span>0%</span><span>100%</span>
            </div>
          </div>

          <!-- Temperature -->
          <div>
            <div class="flex items-center justify-between text-xs mb-2">
              <span class="text-text-secondary tracking-wider uppercase">核心温度</span>
              <span class="font-mono font-bold" :class="dog.temperature > 55 ? 'text-accent-red' : dog.temperature > 45 ? 'text-accent-yellow' : 'text-accent-green'">
                {{ dog.temperature }}°C
              </span>
            </div>
            <div class="h-2 bg-bg-primary rounded-full overflow-hidden">
              <div class="h-full rounded-full"
                :class="dog.temperature > 55 ? 'bg-accent-red' : dog.temperature > 45 ? 'bg-accent-yellow' : 'bg-accent-green'"
                :style="{ width: Math.min(dog.temperature / 70 * 100, 100) + '%' }"></div>
            </div>
            <div class="flex justify-between text-[10px] font-mono text-text-muted mt-1">
              <span>20°C</span><span>70°C</span>
            </div>
          </div>

          <!-- Position -->
          <div>
            <div class="text-xs text-text-secondary tracking-wider uppercase mb-2">实时位置</div>
            <div class="grid grid-cols-3 gap-2 text-center">
              <div class="border border-border px-2 py-2">
                <div class="text-[10px] text-text-muted font-mono">X</div>
                <div class="text-sm font-mono font-bold text-accent-cyan">{{ dog.position.x.toFixed(2) }}</div>
              </div>
              <div class="border border-border px-2 py-2">
                <div class="text-[10px] text-text-muted font-mono">Y</div>
                <div class="text-sm font-mono font-bold text-accent-cyan">{{ dog.position.y.toFixed(2) }}</div>
              </div>
              <div class="border border-border px-2 py-2">
                <div class="text-[10px] text-text-muted font-mono">YAW</div>
                <div class="text-sm font-mono font-bold text-accent-cyan">{{ dog.orientation.yaw }}°</div>
              </div>
            </div>
          </div>

          <!-- Speed -->
          <div>
            <div class="flex items-center justify-between text-xs mb-2">
              <span class="text-text-secondary tracking-wider uppercase">当前速度</span>
              <span class="font-mono font-bold text-text-primary">{{ dog.speed.toFixed(2) }} m/s</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Telemetry chart + Command log -->
      <div class="space-y-4">
        <div class="panel corner-marks">
          <div class="panel-header">
            <span>遥测数据</span>
            <span class="text-[10px] font-mono text-text-muted">TELEMETRY</span>
          </div>
          <div class="panel-body">
            <div class="h-32 flex items-end gap-px">
              <div v-for="(point, i) in telemetryData.slice(-40)" :key="i"
                class="flex-1 bg-accent-cyan/30 min-w-1 transition-all"
                :style="{ height: Math.max(2, (point.speed / 0.5) * 100) + '%' }">
              </div>
            </div>
            <div class="flex justify-between text-[10px] font-mono text-text-muted mt-2">
              <span>-40s</span><span>速度 (m/s)</span><span>NOW</span>
            </div>
          </div>
        </div>

        <div class="panel corner-marks">
          <div class="panel-header">
            <span>指令日志</span>
            <span class="text-[10px] font-mono text-text-muted">CMD LOG</span>
          </div>
          <div class="panel-body max-h-40 overflow-y-auto">
            <div v-if="commandLog.length === 0" class="text-xs text-text-muted font-mono text-center py-4">
              AWAITING COMMANDS...
            </div>
            <div v-for="(log, i) in commandLog" :key="i" class="text-xs font-mono text-accent-green py-0.5">
              {{ log }}
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
