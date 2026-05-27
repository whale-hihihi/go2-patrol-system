<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { taskStatusLabel, taskStatusColor, formatTime } from '@/composables/useDemoData'
import { useDogsStore } from '@/stores/dogs'
import { useWsStore } from '@/stores/websocket'
import { fetchPatrols, createPatrol, updatePatrol, deletePatrol as apiDeletePatrol, deployPatrol, cancelPatrol } from '@/composables/useBackendApi'
import GridScene3D from '@/components/map/GridScene3D.vue'
import type { RouteData } from '@/components/map/GridScene3D.vue'
import type { PatrolTask } from '@/types'

const dogsStore = useDogsStore()
const wsStore = useWsStore()
const tasks = ref<PatrolTask[]>([])
const loading = ref(false)
const showCreateForm = ref(false)
const newTaskName = ref('')
const selectedDog = ref('')

// Waypoints now in meters (x, y)
const waypoints = ref<Array<{ x: number; y: number; action: string }>>([])

onMounted(loadTasks)

const displayTasks = computed(() => {
  const wsMap = new Map(wsStore.tasks.map(t => [t.id, t]))
  return tasks.value.map(t => {
    const wsTask = wsMap.get(t.id)
    if (wsTask && (wsTask.progress > t.progress || wsTask.status !== t.status)) {
      return { ...t, progress: wsTask.progress, status: wsTask.status }
    }
    return t
  })
})

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await fetchPatrols()
  } catch { /* ignore */ }
  loading.value = false
}

// Waypoint editing via 3D grid
function onGridClick(x: number, y: number) {
  waypoints.value.push({ x, y, action: 'PASS' })
}

function onGridRightClick(x: number, y: number) {
  if (waypoints.value.length === 0) return
  let minDist = Infinity
  let minIdx = -1
  waypoints.value.forEach((wp, i) => {
    const d = Math.hypot(wp.x - x, wp.y - y)
    if (d < minDist) { minDist = d; minIdx = i }
  })
  if (minDist < 3 && minIdx >= 0) {
    waypoints.value.splice(minIdx, 1)
  }
}

// Route preview for the editing map
const editRoute = computed<RouteData[]>(() => {
  if (waypoints.value.length === 0) return []
  return [{
    id: '__edit__',
    waypoints: waypoints.value.map(wp => ({ x: wp.x, y: wp.y })),
    color: '#00e5ff',
  }]
})

function addWaypoint() {
  const offset = waypoints.value.length * 1.5
  waypoints.value.push({
    x: Math.round((-4 + offset) * 10) / 10,
    y: Math.round((Math.random() - 0.5) * 6 * 10) / 10,
    action: 'PASS',
  })
}

function removeWaypoint(idx: number) {
  waypoints.value.splice(idx, 1)
}

async function handleCreate() {
  if (!newTaskName.value.trim()) return
  try {
    const data: any = {
      task_name: newTaskName.value.trim(),
      assigned_dog_id: selectedDog.value || undefined,
      waypoints: waypoints.value.map((w, i) => ({
        sequence_order: i + 1,
        latitude: w.x,
        longitude: w.y,
        action_type: w.action,
      })),
    }
    const task = await createPatrol(data)
    tasks.value.unshift(task)
    showCreateForm.value = false
    newTaskName.value = ''
    selectedDog.value = ''
    waypoints.value = []
  } catch (e) {
    console.error('创建任务失败', e)
  }
}

async function handleDelete(taskId: string) {
  try {
    await apiDeletePatrol(taskId)
    tasks.value = tasks.value.filter(t => t.id !== taskId)
  } catch (e) {
    console.error('删除任务失败', e)
  }
}

async function handleStatusChange(taskId: string, action: string) {
  try {
    let updated
    if (action === 'DEPLOYED') {
      updated = await deployPatrol(taskId)
    } else if (action === 'SAVED') {
      updated = await cancelPatrol(taskId)
    } else {
      updated = await updatePatrol(taskId, { status: action })
    }
    const idx = tasks.value.findIndex(t => t.id === taskId)
    if (idx >= 0) tasks.value[idx] = updated
  } catch (e) {
    console.error('更新任务状态失败', e)
  }
}

function dogName(dogId: string) {
  return dogsStore.dogs.find(d => d.id === dogId)?.name || dogId
}
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-widest text-text-primary">巡逻任务</h1>
        <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">PATROL OPERATIONS MANAGEMENT</p>
      </div>
      <button class="btn-tactical primary" @click="showCreateForm = !showCreateForm">
        {{ showCreateForm ? '取消' : '+ 新建任务' }}
      </button>
    </div>

    <!-- Create task form -->
    <div v-if="showCreateForm" class="panel corner-marks">
      <div class="panel-header">
        <span>创建巡逻任务</span>
        <span class="text-[10px] font-mono text-text-muted">NEW PATROL OP</span>
      </div>
      <div class="panel-body space-y-4">
        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase">任务名称</label>
            <input v-model="newTaskName" class="input-tactical" placeholder="PATROL-XXXX" />
          </div>
          <div>
            <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase">分配设备</label>
            <select v-model="selectedDog" class="input-tactical">
              <option value="">-- 选择机器狗 --</option>
              <option v-for="dog in dogsStore.dogs" :key="dog.id" :value="dog.id">{{ dog.name }}</option>
            </select>
          </div>
        </div>

        <!-- 3D Grid for waypoint placement -->
        <div>
          <div class="flex items-center justify-between mb-2">
            <label class="text-xs text-text-secondary tracking-wider uppercase">航点规划 (三维坐标系)</label>
            <div class="flex items-center gap-3">
              <span class="text-[10px] font-mono text-text-muted">左键添加 / 右键删除</span>
              <button @click="addWaypoint" class="text-[10px] font-mono text-accent-cyan hover:text-accent-cyan/80 transition-colors">
                + 添加航点
              </button>
            </div>
          </div>
          <div class="h-72 border border-border">
            <GridScene3D
              :routes="editRoute"
              :editable="true"
              class="w-full h-full"
              @grid-click="onGridClick"
              @grid-right-click="onGridRightClick"
            />
          </div>
        </div>

        <!-- Waypoint table -->
        <div>
          <div class="flex items-center justify-between mb-2">
            <label class="text-xs text-text-secondary tracking-wider uppercase">航点列表 ({{ waypoints.length }})</label>
          </div>
          <div class="border border-border bg-bg-primary max-h-48 overflow-y-auto">
            <div class="grid grid-cols-[40px_1fr_1fr_100px_40px] text-[10px] font-mono text-accent-cyan uppercase tracking-wider border-b border-border px-3 py-2 sticky top-0 bg-bg-primary">
              <span>序号</span><span>X (m)</span><span>Y (m)</span><span>动作</span><span></span>
            </div>
            <div v-for="(wp, idx) in waypoints" :key="idx"
              class="grid grid-cols-[40px_1fr_1fr_100px_40px] items-center text-xs font-mono px-3 py-2 border-b border-border/50 hover:bg-bg-card/50 transition-colors">
              <span class="text-accent-cyan font-bold">{{ idx + 1 }}</span>
              <input v-model.number="wp.x" step="0.1" class="bg-transparent border-none text-text-primary outline-none w-20" />
              <input v-model.number="wp.y" step="0.1" class="bg-transparent border-none text-text-primary outline-none w-20" />
              <select v-model="wp.action" class="bg-transparent text-text-primary text-[10px] outline-none">
                <option value="PASS">通过</option>
                <option value="SCAN">扫描</option>
                <option value="HOVER">悬停</option>
                <option value="OBSERVE">观察</option>
              </select>
              <button @click="removeWaypoint(idx)" class="text-text-muted hover:text-accent-red transition-colors text-sm">&times;</button>
            </div>
            <div v-if="waypoints.length === 0" class="text-center text-text-muted text-xs py-4 font-mono">
              在上方三维地图上点击添加航点
            </div>
          </div>
        </div>

        <div class="flex gap-3">
          <button class="btn-tactical primary" @click="handleCreate">创建任务</button>
          <button class="btn-tactical" @click="showCreateForm = false">取消</button>
        </div>
      </div>
    </div>

    <!-- Task list -->
    <div class="panel corner-marks">
      <div class="panel-header">
        <span>任务列表</span>
        <span class="text-[10px] font-mono text-text-muted">{{ displayTasks.length }} OPERATIONS</span>
      </div>
      <div class="overflow-x-auto">
        <table class="data-table">
          <thead>
            <tr>
              <th>任务名称</th>
              <th>设备</th>
              <th>状态</th>
              <th>进度</th>
              <th>航点</th>
              <th>创建时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="task in displayTasks" :key="task.id">
              <td class="font-medium">{{ task.name }}</td>
              <td class="font-mono text-text-secondary">{{ dogName(task.dogId) }}</td>
              <td>
                <span class="text-[10px] font-mono px-2 py-0.5 border" :class="[taskStatusColor(task.status), 'border-current/20']">
                  {{ taskStatusLabel(task.status) }}
                </span>
              </td>
              <td>
                <div class="flex items-center gap-2">
                  <div class="w-20 h-1 bg-bg-primary rounded-full overflow-hidden">
                    <div class="h-full bg-accent-cyan rounded-full" :style="{ width: task.progress + '%' }"></div>
                  </div>
                  <span class="font-mono text-text-secondary text-[10px]">{{ task.progress }}%</span>
                </div>
              </td>
              <td class="font-mono text-text-secondary text-[10px]">{{ task.waypoints?.length || 0 }} WP</td>
              <td class="font-mono text-text-secondary">{{ formatTime(task.createdAt) }}</td>
              <td>
                <div class="flex gap-2">
                  <button v-if="task.status === 'active'" @click="handleStatusChange(task.id, 'SAVED')" class="text-[10px] text-accent-yellow hover:underline font-mono">暂停</button>
                  <button v-if="task.status === 'pending'" @click="handleStatusChange(task.id, 'DEPLOYED')" class="text-[10px] text-accent-cyan hover:underline font-mono">部署</button>
                  <button @click="handleDelete(task.id)" class="text-[10px] text-accent-red hover:underline font-mono">删除</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="displayTasks.length === 0 && !loading" class="text-center text-text-muted text-xs py-6 font-mono">
          NO PATROL OPERATIONS
        </div>
      </div>
    </div>
  </div>
</template>
