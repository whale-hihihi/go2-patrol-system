<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useDogsStore } from '@/stores/dogs'
import { useWsStore } from '@/stores/websocket'
import GridScene3D from '@/components/map/GridScene3D.vue'
import type { DogMarkerData, RouteData } from '@/components/map/GridScene3D.vue'

const dogsStore = useDogsStore()
const wsStore = useWsStore()

const gridRef = ref<InstanceType<typeof GridScene3D>>()
const showDogs = ref(true)

// The dog ID we animate (first real dog, or virtual)
const animDogId = computed(() => {
  if (dogsStore.dogs.length > 0) return dogsStore.dogs[0].id
  return 'go2-001'
})

// Starting position is always origin (0, 0)
const dogStart = { x: 0, y: 0, yaw: 0 }

// Waypoint editing state
const editMode = ref(true)
const waypoints = ref<Array<{ x: number; y: number }>>([])

// Patrol execution state
const execActive = ref(false)
const execPreparing = ref(false) // 20s 站立准备阶段
const prepCountdown = ref(0)
const execProgress = ref(0)
let execAnimId = 0
let prepTimerId = 0

// The full route = [dogStart] + user waypoints
const fullRoute = computed(() => {
  return [dogStart, ...waypoints.value]
})

const dogMarkers = computed<DogMarkerData[]>(() => {
  if (!showDogs.value) return []

  const markers: DogMarkerData[] = []

  for (const dog of dogsStore.dogs) {
    markers.push({
      id: dog.id,
      name: dog.name,
      x: dog.position.x,
      y: dog.position.y,
      yaw: dog.orientation?.yaw || 0,
      status: dog.status,
    })
  }

  // Virtual dog if no real dogs
  if (markers.length === 0) {
    markers.push({
      id: 'go2-001',
      name: 'GO2-001',
      x: dogStart.x,
      y: dogStart.y,
      yaw: dogStart.yaw,
      status: 'online',
    })
  }

  return markers
})

const displayRoutes = computed<RouteData[]>(() => {
  const routes: RouteData[] = []

  if (fullRoute.value.length >= 2) {
    routes.push({
      id: '__user__',
      waypoints: fullRoute.value.map(wp => ({ x: wp.x, y: wp.y })),
      color: '#00e5ff',
    })
  }

  return routes
})

function onGridClick(x: number, y: number) {
  if (!editMode.value || execActive.value) return
  waypoints.value.push({ x, y })
}

function onGridRightClick(x: number, y: number) {
  if (!editMode.value || execActive.value) return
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

function clearWaypoints() {
  if (execActive.value) return
  waypoints.value = []
}

function removeWaypoint(idx: number) {
  waypoints.value.splice(idx, 1)
}

function totalRouteDistance() {
  const route = fullRoute.value
  let dist = 0
  for (let i = 1; i < route.length; i++) {
    dist += Math.hypot(route[i].x - route[i - 1].x, route[i].y - route[i - 1].y)
  }
  return dist
}

function startPatrol() {
  const route = fullRoute.value
  if (route.length < 2) return
  if (execActive.value) {
    stopPatrol()
    return
  }

  execActive.value = true
  editMode.value = false
  execProgress.value = 0

  const wps = route.map(wp => ({ x: wp.x, y: wp.y }))
  const speed = 1.0
  const totalDist = totalRouteDistance()
  if (totalDist <= 0) {
    execActive.value = false
    editMode.value = true
    return
  }
  const duration = (totalDist / speed) * 1000
  const dogId = animDogId.value

  // Snap dog to start immediately
  gridRef.value?.setDogPosition(dogId, wps[0].x, wps[0].y, 0)

  // 20s 准备阶段（等待狗站立）
  execPreparing.value = true
  prepCountdown.value = 20

  prepTimerId = window.setInterval(() => {
    prepCountdown.value--
    if (prepCountdown.value <= 0) {
      window.clearInterval(prepTimerId)
      execPreparing.value = false
      beginMove(wps, duration, totalDist, dogId)
    }
  }, 1000)
}

function beginMove(wps: { x: number; y: number }[], duration: number, totalDist: number, dogId: string) {
  const startTime = performance.now()

  function tick(now: number) {
    const elapsed = now - startTime
    const t = Math.min(elapsed / duration, 1)
    execProgress.value = Math.round(t * 100)

    // Find current segment
    let accumulated = 0
    const targetDist = t * totalDist
    let posX = wps[0].x, posY = wps[0].y, yaw = 0

    for (let i = 1; i < wps.length; i++) {
      const segDist = Math.hypot(wps[i].x - wps[i - 1].x, wps[i].y - wps[i - 1].y)
      if (accumulated + segDist >= targetDist) {
        const localT = segDist > 0 ? (targetDist - accumulated) / segDist : 0
        posX = wps[i - 1].x + (wps[i].x - wps[i - 1].x) * localT
        posY = wps[i - 1].y + (wps[i].y - wps[i - 1].y) * localT
        yaw = Math.atan2(wps[i].y - wps[i - 1].y, wps[i].x - wps[i - 1].x)
        break
      }
      accumulated += segDist
      posX = wps[i].x
      posY = wps[i].y
    }

    // Direct Three.js position update
    gridRef.value?.setDogPosition(dogId, posX, posY, yaw)

    if (t < 1) {
      execAnimId = requestAnimationFrame(tick)
    } else {
      execActive.value = false
      editMode.value = true
      execProgress.value = 100
    }
  }
  execAnimId = requestAnimationFrame(tick)
}

function stopPatrol() {
  execActive.value = false
  execPreparing.value = false
  prepCountdown.value = 0
  editMode.value = true
  execProgress.value = 0
  cancelAnimationFrame(execAnimId)
  window.clearInterval(prepTimerId)
}

onUnmounted(stopPatrol)
</script>

<template>
  <div class="h-[calc(100vh-5.5rem)] flex flex-col -m-5 relative">
    <!-- Top left -->
    <div class="absolute top-4 left-4 z-10 flex flex-col gap-2">
      <div class="panel">
        <div class="panel-body !p-2 flex flex-col gap-1.5">
          <button
            class="text-[10px] font-mono tracking-wider px-3 py-1.5 border transition-colors text-left w-full"
            :class="showDogs ? 'border-accent-cyan/30 text-accent-cyan bg-accent-cyan/5' : 'border-border text-text-muted'"
            @click="showDogs = !showDogs"
          >
            设备
          </button>
        </div>
      </div>

      <!-- Dog info -->
      <div class="panel">
        <div class="panel-body !p-2.5 space-y-1 min-w-44">
          <div class="text-[10px] font-mono text-accent-cyan tracking-wider mb-1">LIVE TRACKING</div>
          <div v-for="dog in dogMarkers.slice(0, 3)" :key="dog.id" class="flex items-center justify-between text-[10px]">
            <div class="flex items-center gap-2">
              <span class="status-dot" :class="dog.status === 'offline' ? 'offline' : 'online'"></span>
              <span class="text-text-primary font-medium">{{ dog.name }}</span>
            </div>
            <span class="font-mono text-text-secondary">
              {{ dog.x.toFixed(1) }}, {{ dog.y.toFixed(1) }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Right side: waypoint panel -->
    <div class="absolute top-4 right-4 z-10 w-56">
      <div class="panel">
        <div class="panel-header">
          <span class="text-xs">巡逻路线规划</span>
          <span class="text-[10px] font-mono text-text-muted">{{ waypoints.length }} 航点</span>
        </div>
        <div class="panel-body !p-2.5 space-y-2">
          <!-- Status -->
          <div v-if="execPreparing" class="px-1 space-y-1">
            <div class="flex items-center gap-2">
              <span class="w-1.5 h-1.5 rounded-full bg-accent-yellow animate-pulse"></span>
              <span class="text-[10px] font-mono text-accent-yellow">设备准备中</span>
              <span class="text-[10px] font-mono text-accent-yellow ml-auto">{{ prepCountdown }}s</span>
            </div>
            <div class="w-full h-1 bg-bg-primary rounded-full overflow-hidden">
              <div class="h-full bg-accent-yellow rounded-full transition-all duration-1000" :style="{ width: ((20 - prepCountdown) / 20 * 100) + '%' }"></div>
            </div>
            <div class="text-[9px] font-mono text-text-muted">等待机器狗站立就绪...</div>
          </div>
          <div v-else-if="execActive" class="flex items-center gap-2 px-1">
            <span class="w-1.5 h-1.5 rounded-full bg-accent-green animate-pulse"></span>
            <span class="text-[10px] font-mono text-accent-green">执行中</span>
            <div class="flex-1 h-1 bg-bg-primary rounded-full overflow-hidden">
              <div class="h-full bg-accent-green rounded-full transition-all duration-200" :style="{ width: execProgress + '%' }"></div>
            </div>
            <span class="text-[10px] font-mono text-accent-green">{{ execProgress }}%</span>
          </div>
          <div v-else class="text-[10px] font-mono text-text-muted px-1">
            {{ editMode ? '左键添加航点 / 右键删除' : '巡逻已完成' }}
          </div>

          <!-- Route list: start + waypoints -->
          <div class="max-h-52 overflow-y-auto">
            <div class="flex items-center text-[10px] font-mono px-2 py-1.5 border-b border-border/50 bg-accent-green/5">
              <div class="flex items-center gap-2">
                <span class="w-4 h-4 rounded-full bg-accent-green/20 border border-accent-green/60 flex items-center justify-center text-accent-green text-[8px] font-bold">S</span>
                <span class="text-accent-green">起点 ({{ dogStart.x.toFixed(1) }}, {{ dogStart.y.toFixed(1) }})</span>
              </div>
            </div>
            <div v-for="(wp, idx) in waypoints" :key="idx"
              class="flex items-center justify-between text-[10px] font-mono px-2 py-1.5 border-b border-border/50 hover:bg-bg-card/50 transition-colors">
              <div class="flex items-center gap-2">
                <span class="w-4 h-4 rounded-full border border-accent-cyan/40 flex items-center justify-center text-accent-cyan text-[8px] font-bold">{{ idx + 1 }}</span>
                <span class="text-text-primary">({{ wp.x.toFixed(1) }}, {{ wp.y.toFixed(1) }})</span>
              </div>
              <button v-if="editMode && !execActive" @click="removeWaypoint(idx)"
                class="text-text-muted hover:text-accent-red transition-colors">&times;</button>
            </div>
            <div v-if="waypoints.length === 0" class="text-[10px] font-mono text-text-muted text-center py-2">
              在地图上点击添加航点
            </div>
          </div>

          <!-- Route info -->
          <div v-if="waypoints.length >= 1" class="text-[10px] font-mono text-text-secondary px-1">
            总距离: {{ totalRouteDistance().toFixed(1) }}m
          </div>

          <!-- Buttons -->
          <div class="flex gap-2 pt-1">
            <button
              class="btn-tactical flex-1 text-[10px] py-1.5"
              :class="execActive ? '!border-accent-red text-accent-red' : waypoints.length >= 1 ? 'primary' : ''"
              :disabled="!execActive && waypoints.length < 1"
              @click="startPatrol"
            >
              {{ execActive ? '停止' : '执行巡逻' }}
            </button>
            <button
              v-if="!execActive && waypoints.length > 0"
              class="btn-tactical text-[10px] py-1.5"
              @click="clearWaypoints"
            >
              清除
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 3D Grid Scene -->
    <GridScene3D
      ref="gridRef"
      :dogs="dogMarkers"
      :routes="displayRoutes"
      :editable="editMode && !execActive"
      class="flex-1"
      @grid-click="onGridClick"
      @grid-right-click="onGridRightClick"
    />
  </div>
</template>
