<script setup lang="ts">
import { computed } from 'vue'
import { useDogsStore } from '@/stores/dogs'
import { useWsStore } from '@/stores/websocket'
import { statusLabel, statusColor, alertLevelColor, alertLevelBg, taskStatusLabel, taskStatusColor, formatTime } from '@/composables/useDemoData'

const dogsStore = useDogsStore()
const wsStore = useWsStore()

const dogs = computed(() => dogsStore.dogs)
const alerts = computed(() => wsStore.alerts)
const tasks = computed(() => wsStore.tasks)

const onlineCount = computed(() => dogs.value.filter(d => d.status !== 'offline').length)
const patrolCount = computed(() => dogs.value.filter(d => d.status === 'patrolling').length)
const criticalAlerts = computed(() => alerts.value.filter(a => !a.acknowledged).length)
</script>

<template>
  <div class="space-y-5">
    <!-- Page header -->
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-widest text-text-primary">态势总览</h1>
        <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">SITUATIONAL AWARENESS DASHBOARD</p>
      </div>
      <div class="flex items-center gap-3">
        <span class="text-[10px] font-mono text-text-muted tracking-wider">REFRESH: REALTIME</span>
        <span class="status-dot" :class="wsStore.connected ? 'online' : 'offline'"></span>
      </div>
    </div>

    <!-- Stats row -->
    <div class="grid grid-cols-4 gap-4">
      <div class="panel corner-marks">
        <div class="panel-body flex items-center gap-4">
          <div class="hex-badge bg-accent-cyan/10 text-accent-cyan">{{ dogs.length }}</div>
          <div>
            <div class="text-[10px] text-text-muted uppercase tracking-wider font-mono">总设备数</div>
            <div class="text-lg font-bold text-text-primary font-display">TOTAL UNITS</div>
          </div>
        </div>
      </div>
      <div class="panel corner-marks">
        <div class="panel-body flex items-center gap-4">
          <div class="hex-badge bg-accent-green/10 text-accent-green">{{ onlineCount }}</div>
          <div>
            <div class="text-[10px] text-text-muted uppercase tracking-wider font-mono">在线</div>
            <div class="text-lg font-bold text-accent-green font-display">ONLINE</div>
          </div>
        </div>
      </div>
      <div class="panel corner-marks">
        <div class="panel-body flex items-center gap-4">
          <div class="hex-badge bg-accent-blue/10 text-accent-blue">{{ patrolCount }}</div>
          <div>
            <div class="text-[10px] text-text-muted uppercase tracking-wider font-mono">巡逻中</div>
            <div class="text-lg font-bold text-accent-blue font-display">ON PATROL</div>
          </div>
        </div>
      </div>
      <div class="panel corner-marks" :class="criticalAlerts > 0 ? 'box-glow-red' : ''">
        <div class="panel-body flex items-center gap-4">
          <div class="hex-badge" :class="criticalAlerts > 0 ? 'bg-accent-red/10 text-accent-red' : 'bg-bg-card text-text-muted'">{{ criticalAlerts }}</div>
          <div>
            <div class="text-[10px] text-text-muted uppercase tracking-wider font-mono">未处理告警</div>
            <div class="text-lg font-bold font-display" :class="criticalAlerts > 0 ? 'text-accent-red' : 'text-text-muted'">ALERTS</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Main content: dog cards + right column -->
    <div class="grid grid-cols-3 gap-4">
      <!-- Dog status cards -->
      <div class="col-span-2 space-y-3">
        <div class="flex items-center justify-between mb-1">
          <span class="text-xs font-bold tracking-widest text-accent-cyan uppercase">设备状态</span>
          <span class="text-[10px] font-mono text-text-muted">UNIT STATUS</span>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div v-for="dog in dogs" :key="dog.id" class="panel corner-marks hover:bg-bg-card-hover transition-colors cursor-pointer" @click="$router.push(`/dogs/${dog.id}`)">
            <div class="panel-body space-y-3">
              <!-- Header -->
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2">
                  <span class="status-dot" :class="dog.status === 'online' || dog.status === 'patrolling' ? 'online' : dog.status === 'charging' ? 'warning' : 'offline'"></span>
                  <span class="font-bold text-sm tracking-wide">{{ dog.name }}</span>
                </div>
                <span class="text-[10px] font-mono px-2 py-0.5 border" :class="[statusColor(dog.status), `border-current/20`]">
                  {{ statusLabel(dog.status) }}
                </span>
              </div>

              <!-- Battery -->
              <div>
                <div class="flex items-center justify-between text-[10px] mb-1">
                  <span class="text-text-muted font-mono">BAT</span>
                  <span class="font-mono" :class="dog.battery > 50 ? 'text-accent-green' : dog.battery > 20 ? 'text-accent-yellow' : 'text-accent-red'">
                    {{ dog.battery }}%
                  </span>
                </div>
                <div class="h-1 bg-bg-primary rounded-full overflow-hidden">
                  <div class="h-full rounded-full transition-all duration-500"
                    :class="dog.battery > 50 ? 'bg-accent-green' : dog.battery > 20 ? 'bg-accent-yellow' : 'bg-accent-red'"
                    :style="{ width: dog.battery + '%' }"></div>
                </div>
              </div>

              <!-- Stats row -->
              <div class="grid grid-cols-3 gap-2 text-[10px] font-mono">
                <div>
                  <div class="text-text-muted">POS</div>
                  <div class="text-text-primary">{{ dog.position.x.toFixed(1) }}, {{ dog.position.y.toFixed(1) }}</div>
                </div>
                <div>
                  <div class="text-text-muted">SPD</div>
                  <div class="text-text-primary">{{ dog.speed.toFixed(1) }} m/s</div>
                </div>
                <div>
                  <div class="text-text-muted">TEMP</div>
                  <div class="text-text-primary">{{ dog.temperature }}°C</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Right column: alerts + tasks -->
      <div class="space-y-4">
        <!-- Active alerts -->
        <div class="panel corner-marks scan-lines">
          <div class="panel-header">
            <span>实时告警</span>
            <span class="text-[10px] font-mono text-text-muted">{{ alerts.length }} ITEMS</span>
          </div>
          <div class="panel-body space-y-2 max-h-64 overflow-y-auto">
            <div v-for="alert in alerts.slice(0, 6)" :key="alert.id"
              class="border px-3 py-2 text-xs"
              :class="alertLevelBg(alert.level)">
              <div class="flex items-center justify-between mb-1">
                <span class="font-mono font-medium" :class="alertLevelColor(alert.level)">
                  {{ alert.level.toUpperCase() }}
                </span>
                <span class="text-text-muted font-mono text-[10px]">{{ formatTime(alert.timestamp) }}</span>
              </div>
              <p class="text-text-primary text-xs leading-snug">{{ alert.message }}</p>
            </div>
            <div v-if="alerts.length === 0" class="text-center text-text-muted text-xs py-4 font-mono">
              NO ACTIVE ALERTS
            </div>
          </div>
        </div>

        <!-- Patrol tasks -->
        <div class="panel corner-marks">
          <div class="panel-header">
            <span>巡逻任务</span>
            <span class="text-[10px] font-mono text-text-muted">PATROL OPS</span>
          </div>
          <div class="panel-body space-y-2">
            <div v-for="task in tasks" :key="task.id" class="border border-border px-3 py-2.5">
              <div class="flex items-center justify-between mb-1.5">
                <span class="text-xs font-medium">{{ task.name }}</span>
                <span class="text-[10px] font-mono" :class="taskStatusColor(task.status)">
                  {{ taskStatusLabel(task.status) }}
                </span>
              </div>
              <div class="flex items-center gap-2">
                <div class="flex-1 h-1 bg-bg-primary rounded-full overflow-hidden">
                  <div class="h-full rounded-full bg-accent-cyan transition-all duration-500"
                    :style="{ width: task.progress + '%' }"></div>
                </div>
                <span class="text-[10px] font-mono text-text-secondary">{{ task.progress }}%</span>
              </div>
              <div class="text-[10px] text-text-muted font-mono mt-1">{{ task.dogName }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
