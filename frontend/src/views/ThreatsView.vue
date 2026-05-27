<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useWsStore } from '@/stores/websocket'
import { alertLevelColor, alertLevelBg, formatTime } from '@/composables/useDemoData'
import { fetchAlerts, alertAction, fetchAlertStats, fetchThreatArchive, fetchThreatDetail } from '@/composables/useBackendApi'
import type { Alert, ThreatArchive } from '@/types'

const wsStore = useWsStore()
const backendAlerts = ref<Alert[]>([])
const stats = ref({ total: 0, unacknowledged: 0, critical: 0 })

const allAlerts = computed(() => backendAlerts.value.length > 0 ? backendAlerts.value : wsStore.alerts)
const filterLevel = ref<string>('all')
const filterType = ref<string>('all')
const activeTab = ref<'alerts' | 'archive'>('alerts')

const alerts = computed(() => {
  return allAlerts.value.filter(a => {
    if (filterLevel.value !== 'all' && a.level !== filterLevel.value) return false
    if (filterType.value !== 'all' && a.type !== filterType.value) return false
    return true
  })
})

const typeLabels: Record<string, string> = {
  intrusion: '入侵检测', fire: '火灾报警', obstacle: '障碍物',
  system: '系统', low_battery: '低电量', offline: '离线'
}

// ── Archive state ──
const archive = ref<ThreatArchive[]>([])
const archiveFilter = ref({ status: 'all', level: 'all' })
const selectedThreat = ref<ThreatArchive | null>(null)

const filteredArchive = computed(() => {
  return archive.value.filter(t => {
    if (archiveFilter.value.status !== 'all' && t.status !== archiveFilter.value.status) return false
    if (archiveFilter.value.level !== 'all' && t.threat_level !== archiveFilter.value.level) return false
    return true
  })
})

const archiveStats = computed(() => ({
  total: archive.value.length,
  critical: archive.value.filter(t => t.threat_level === 'CRITICAL').length,
  pending: archive.value.filter(t => t.status === 'PENDING').length,
  resolved: archive.value.filter(t => t.status === 'RESOLVED').length,
}))

const threatTypeLabels: Record<string, string> = {
  INTRUSION: '入侵', SUSPICIOUS_VEHICLE: '可疑车辆', FIRE: '火灾',
  WILDLIFE: '动物', OBSTACLE: '障碍物', UNKNOWN: '未知',
}

function levelColor(level: string) {
  return level === 'CRITICAL' ? 'text-accent-red' : level === 'HIGH' ? 'text-accent-orange' : level === 'MEDIUM' ? 'text-accent-yellow' : 'text-accent-blue'
}

function levelBg(level: string) {
  return level === 'CRITICAL' ? 'bg-accent-red/10 border-accent-red/30' : level === 'HIGH' ? 'bg-accent-orange/10 border-accent-orange/30' : level === 'MEDIUM' ? 'bg-accent-yellow/10 border-accent-yellow/30' : 'bg-accent-blue/10 border-accent-blue/30'
}

function statusLabel(s: string) {
  const m: Record<string, string> = { PENDING: '待确认', CONFIRMED: '已确认', DISMISSED: '已忽略', TRACKING: '追踪中', ESCALATED: '已升级', RESOLVED: '已解决' }
  return m[s] || s
}

function statusColor(s: string) {
  const m: Record<string, string> = { PENDING: 'text-accent-yellow', CONFIRMED: 'text-accent-cyan', DISMISSED: 'text-text-muted', TRACKING: 'text-accent-orange', ESCALATED: 'text-accent-red', RESOLVED: 'text-accent-green' }
  return m[s] || 'text-text-secondary'
}

async function selectThreat(t: ThreatArchive) {
  try {
    selectedThreat.value = await fetchThreatDetail(t.threat_id)
  } catch { selectedThreat.value = t }
}

onMounted(async () => {
  try {
    backendAlerts.value = await fetchAlerts()
    stats.value = await fetchAlertStats()
  } catch { /* ignore */ }
  loadArchive()
})

async function loadArchive() {
  try {
    archive.value = await fetchThreatArchive({ limit: 200 })
  } catch { /* ignore */ }
}

async function acknowledgeAlert(id: string) {
  try {
    const updated = await alertAction(id, 'acknowledge')
    const idx = backendAlerts.value.findIndex(a => a.id === id)
    if (idx >= 0) backendAlerts.value[idx] = updated
  } catch { /* ignore */ }
}

async function resolveAlert(id: string) {
  try {
    const updated = await alertAction(id, 'resolve')
    const idx = backendAlerts.value.findIndex(a => a.id === id)
    if (idx >= 0) backendAlerts.value[idx] = updated
  } catch { /* ignore */ }
}
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-widest text-text-primary">威胁告警</h1>
        <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">THREAT DETECTION & ALERT SYSTEM</p>
      </div>
      <div class="flex items-center gap-2">
        <span class="hex-badge bg-accent-red/10 text-accent-red text-sm">{{ alerts.filter(a => !a.acknowledged).length }}</span>
        <span class="text-xs text-text-muted font-mono">UNACKNOWLEDGED</span>
      </div>
    </div>

    <!-- Tab bar -->
    <div class="flex gap-1 border-b border-border">
      <button
        class="px-4 py-2 text-xs font-mono tracking-wider border-b-2 transition-colors -mb-px"
        :class="activeTab === 'alerts' ? 'border-accent-cyan text-accent-cyan' : 'border-transparent text-text-muted hover:text-text-secondary'"
        @click="activeTab = 'alerts'"
      >实时告警</button>
      <button
        class="px-4 py-2 text-xs font-mono tracking-wider border-b-2 transition-colors -mb-px"
        :class="activeTab === 'archive' ? 'border-accent-cyan text-accent-cyan' : 'border-transparent text-text-muted hover:text-text-secondary'"
        @click="activeTab = 'archive'; loadArchive()"
      >威胁档案</button>
    </div>

    <!-- ═══════ Alerts Tab ═══════ -->
    <template v-if="activeTab === 'alerts'">
      <!-- Filters -->
      <div class="flex gap-3">
        <select v-model="filterLevel" class="input-tactical !w-auto !py-2 !px-3 text-xs">
          <option value="all">所有级别</option>
          <option value="critical">CRITICAL</option>
          <option value="warning">WARNING</option>
          <option value="info">INFO</option>
        </select>
        <select v-model="filterType" class="input-tactical !w-auto !py-2 !px-3 text-xs">
          <option value="all">所有类型</option>
          <option value="intrusion">入侵检测</option>
          <option value="fire">火灾报警</option>
          <option value="obstacle">障碍物</option>
          <option value="low_battery">低电量</option>
          <option value="offline">离线</option>
          <option value="system">系统</option>
        </select>
      </div>

      <!-- Alert feed -->
      <div class="grid grid-cols-3 gap-4">
        <!-- Live feed -->
        <div class="col-span-2 panel corner-marks scan-lines">
          <div class="panel-header">
            <span>实时告警流</span>
            <span class="text-[10px] font-mono text-text-muted">LIVE FEED</span>
          </div>
          <div class="panel-body space-y-2 max-h-[60vh] overflow-y-auto">
            <div v-for="alert in alerts" :key="alert.id"
              class="border px-4 py-3 transition-colors"
              :class="[alertLevelBg(alert.level), alert.resolved ? 'opacity-50' : '']">
              <div class="flex items-start justify-between gap-3">
                <div class="flex-1">
                  <div class="flex items-center gap-3 mb-1.5">
                    <span class="text-[10px] font-mono font-bold px-1.5 py-0.5"
                      :class="alertLevelColor(alert.level)">
                      {{ alert.level.toUpperCase() }}
                    </span>
                    <span class="text-[10px] font-mono text-text-muted">
                      {{ typeLabels[alert.type] || alert.type }}
                    </span>
                    <span v-if="alert.dogName" class="text-[10px] font-mono text-accent-cyan">
                      {{ alert.dogName }}
                    </span>
                  </div>
                  <p class="text-sm text-text-primary leading-snug">{{ alert.message }}</p>
                  <div class="text-[10px] font-mono text-text-muted mt-1.5">{{ formatTime(alert.timestamp) }}</div>
                </div>
                <div class="flex gap-2 shrink-0">
                  <button v-if="!alert.acknowledged"
                    @click="acknowledgeAlert(alert.id)"
                    class="btn-tactical !text-[10px] !px-2 !py-1">
                    确认
                  </button>
                  <button v-if="!alert.resolved"
                    @click="resolveAlert(alert.id)"
                    class="btn-tactical primary !text-[10px] !px-2 !py-1">
                    消除
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Stats + archive -->
        <div class="space-y-4">
          <!-- Alert summary -->
          <div class="panel corner-marks">
            <div class="panel-header">
              <span>告警统计</span>
            </div>
            <div class="panel-body space-y-3">
              <div class="flex items-center justify-between text-sm">
                <span class="flex items-center gap-2">
                  <span class="w-3 h-3 bg-accent-red/30 border border-accent-red/50"></span>
                  <span>紧急</span>
                </span>
                <span class="font-mono font-bold text-accent-red">{{ alerts.filter(a => a.level === 'critical').length }}</span>
              </div>
              <div class="flex items-center justify-between text-sm">
                <span class="flex items-center gap-2">
                  <span class="w-3 h-3 bg-accent-yellow/30 border border-accent-yellow/50"></span>
                  <span>警告</span>
                </span>
                <span class="font-mono font-bold text-accent-yellow">{{ alerts.filter(a => a.level === 'warning').length }}</span>
              </div>
              <div class="flex items-center justify-between text-sm">
                <span class="flex items-center gap-2">
                  <span class="w-3 h-3 bg-accent-blue/30 border border-accent-blue/50"></span>
                  <span>信息</span>
                </span>
                <span class="font-mono font-bold text-accent-blue">{{ alerts.filter(a => a.level === 'info').length }}</span>
              </div>
              <div class="border-t border-border pt-3 mt-3">
                <div class="flex items-center justify-between text-xs">
                  <span class="text-text-muted">已处理</span>
                  <span class="font-mono text-accent-green">{{ alerts.filter(a => a.resolved).length }}/{{ alerts.length }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Recent resolved -->
          <div class="panel corner-marks">
            <div class="panel-header">
              <span>已归档</span>
            </div>
            <div class="panel-body space-y-2 max-h-48 overflow-y-auto">
              <div v-for="alert in alerts.filter(a => a.resolved)" :key="alert.id"
                class="text-xs border border-border/50 px-3 py-2 opacity-60">
                <div class="text-text-primary">{{ alert.message }}</div>
                <div class="text-text-muted font-mono text-[10px] mt-1">{{ formatTime(alert.timestamp) }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ═══════ Archive Tab ═══════ -->
    <template v-if="activeTab === 'archive'">
      <!-- Archive filters -->
      <div class="flex gap-3 items-center">
        <select v-model="archiveFilter.status" class="input-tactical !w-auto !py-2 !px-3 text-xs">
          <option value="all">所有状态</option>
          <option value="PENDING">待确认</option>
          <option value="CONFIRMED">已确认</option>
          <option value="TRACKING">追踪中</option>
          <option value="ESCALATED">已升级</option>
          <option value="RESOLVED">已解决</option>
          <option value="DISMISSED">已忽略</option>
        </select>
        <select v-model="archiveFilter.level" class="input-tactical !w-auto !py-2 !px-3 text-xs">
          <option value="all">所有级别</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
        <div class="flex-1"></div>
        <button @click="loadArchive()" class="btn-tactical !text-[10px] !px-3 !py-1.5">刷新</button>
      </div>

      <!-- Summary badges -->
      <div class="flex gap-3">
        <div class="panel flex-1 !p-3">
          <div class="text-[10px] font-mono text-text-muted tracking-wider">TOTAL</div>
          <div class="text-lg font-mono font-bold text-text-primary">{{ archiveStats.total }}</div>
        </div>
        <div class="panel flex-1 !p-3">
          <div class="text-[10px] font-mono text-text-muted tracking-wider">CRITICAL</div>
          <div class="text-lg font-mono font-bold text-accent-red">{{ archiveStats.critical }}</div>
        </div>
        <div class="panel flex-1 !p-3">
          <div class="text-[10px] font-mono text-text-muted tracking-wider">PENDING</div>
          <div class="text-lg font-mono font-bold text-accent-yellow">{{ archiveStats.pending }}</div>
        </div>
        <div class="panel flex-1 !p-3">
          <div class="text-[10px] font-mono text-text-muted tracking-wider">RESOLVED</div>
          <div class="text-lg font-mono font-bold text-accent-green">{{ archiveStats.resolved }}</div>
        </div>
      </div>

      <div class="grid grid-cols-3 gap-4">
        <!-- Archive table -->
        <div class="col-span-2 panel corner-marks">
          <div class="panel-header">
            <span>威胁记录</span>
            <span class="text-[10px] font-mono text-text-muted">{{ filteredArchive.length }} RECORDS</span>
          </div>
          <div class="panel-body !p-0">
            <table class="w-full text-xs">
              <thead>
                <tr class="border-b border-border text-text-muted font-mono text-[10px] tracking-wider">
                  <th class="text-left px-4 py-2.5">类型</th>
                  <th class="text-left px-4 py-2.5">等级</th>
                  <th class="text-left px-4 py-2.5">状态</th>
                  <th class="text-left px-4 py-2.5">置信度</th>
                  <th class="text-left px-4 py-2.5">检测时间</th>
                  <th class="text-left px-4 py-2.5">来源设备</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="t in filteredArchive" :key="t.threat_id"
                  class="border-b border-border/50 cursor-pointer transition-colors hover:bg-accent-cyan/5"
                  :class="selectedThreat?.threat_id === t.threat_id ? 'bg-accent-cyan/10' : ''"
                  @click="selectThreat(t)">
                  <td class="px-4 py-2.5">
                    <span class="font-mono">{{ threatTypeLabels[t.threat_type] || t.threat_type }}</span>
                  </td>
                  <td class="px-4 py-2.5">
                    <span class="font-mono font-bold" :class="levelColor(t.threat_level)">{{ t.threat_level }}</span>
                  </td>
                  <td class="px-4 py-2.5">
                    <span class="font-mono" :class="statusColor(t.status)">{{ statusLabel(t.status) }}</span>
                  </td>
                  <td class="px-4 py-2.5">
                    <div class="flex items-center gap-2">
                      <div class="w-12 h-1.5 bg-border rounded-full overflow-hidden">
                        <div class="h-full rounded-full"
                          :class="t.confidence > 0.8 ? 'bg-accent-red' : t.confidence > 0.5 ? 'bg-accent-yellow' : 'bg-accent-blue'"
                          :style="{ width: (t.confidence * 100) + '%' }"></div>
                      </div>
                      <span class="font-mono text-text-muted">{{ (t.confidence * 100).toFixed(0) }}%</span>
                    </div>
                  </td>
                  <td class="px-4 py-2.5 font-mono text-text-muted">
                    {{ t.detected_at ? formatTime(t.detected_at) : '--' }}
                  </td>
                  <td class="px-4 py-2.5 font-mono text-text-muted">
                    {{ t.detected_by_dog?.slice(0, 8) || '--' }}
                  </td>
                </tr>
                <tr v-if="filteredArchive.length === 0">
                  <td colspan="6" class="text-center py-8 text-text-muted font-mono text-xs">暂无威胁记录</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Detail panel -->
        <div class="panel corner-marks">
          <div class="panel-header">
            <span>威胁详情</span>
          </div>
          <div class="panel-body space-y-3">
            <template v-if="selectedThreat">
              <div class="space-y-2">
                <div class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">THREAT ID</span>
                  <span class="font-mono text-text-secondary">{{ selectedThreat.threat_id.slice(0, 12) }}...</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">类型</span>
                  <span class="font-mono text-text-primary">{{ threatTypeLabels[selectedThreat.threat_type] || selectedThreat.threat_type }}</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">等级</span>
                  <span class="font-mono font-bold" :class="levelColor(selectedThreat.threat_level)">{{ selectedThreat.threat_level }}</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">状态</span>
                  <span class="font-mono" :class="statusColor(selectedThreat.status)">{{ statusLabel(selectedThreat.status) }}</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">置信度</span>
                  <span class="font-mono text-text-primary">{{ (selectedThreat.confidence * 100).toFixed(1) }}%</span>
                </div>
                <div v-if="selectedThreat.class_label" class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">标签</span>
                  <span class="font-mono text-text-primary">{{ selectedThreat.class_label }}</span>
                </div>
                <div v-if="selectedThreat.latitude" class="flex justify-between text-xs">
                  <span class="text-text-muted font-mono">坐标</span>
                  <span class="font-mono text-text-secondary">{{ Number(selectedThreat.latitude).toFixed(5) }}, {{ Number(selectedThreat.longitude).toFixed(5) }}</span>
                </div>
              </div>
              <div class="border-t border-border pt-2">
                <div class="text-[10px] font-mono text-text-muted tracking-wider mb-1">DESCRIPTION</div>
                <p class="text-xs text-text-primary leading-relaxed">{{ selectedThreat.description || '无描述' }}</p>
              </div>
              <div v-if="selectedThreat.notes" class="border-t border-border pt-2">
                <div class="text-[10px] font-mono text-text-muted tracking-wider mb-1">NOTES</div>
                <p class="text-xs text-text-secondary">{{ selectedThreat.notes }}</p>
              </div>
              <div class="border-t border-border pt-2 space-y-1.5">
                <div class="flex justify-between text-[10px]">
                  <span class="text-text-muted font-mono">检测时间</span>
                  <span class="font-mono text-text-secondary">{{ selectedThreat.detected_at ? formatTime(selectedThreat.detected_at) : '--' }}</span>
                </div>
                <div class="flex justify-between text-[10px]">
                  <span class="text-text-muted font-mono">解决时间</span>
                  <span class="font-mono text-text-secondary">{{ selectedThreat.resolved_at ? formatTime(selectedThreat.resolved_at) : '--' }}</span>
                </div>
                <div class="flex justify-between text-[10px]">
                  <span class="text-text-muted font-mono">检测设备</span>
                  <span class="font-mono text-text-secondary">{{ selectedThreat.detected_by_dog }}</span>
                </div>
              </div>
            </template>
            <div v-else class="text-center py-8 text-text-muted font-mono text-xs">
              点击左侧记录查看详情
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
