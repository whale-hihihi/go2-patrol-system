<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useDogsStore } from '@/stores/dogs'
import { useWsStore } from '@/stores/websocket'
import LiDARCanvas from '@/components/video/LiDARCanvas.vue'
import DetectionOverlay from '@/components/video/DetectionOverlay.vue'

const dogsStore = useDogsStore()
const wsStore = useWsStore()
const dogs = computed(() => dogsStore.dogs)
const wsConnected = computed(() => wsStore.connected)
const selectedDog = ref('')
const connected = ref(false)
const bridgeIp = ref('')
const useProxy = ref(true)
const robotIp = ref('192.168.123.161')

// 从选中的狗获取 LiDAR 数据
const lidarPoints = computed(() => {
  if (!selectedDog.value) return []
  return wsStore.lidarPoints[selectedDog.value] || []
})

// 从选中的狗获取检测数据
const currentDetections = computed(() => {
  if (!selectedDog.value) return []
  return wsStore.detections[selectedDog.value] || []
})

const streamUrl = computed(() => {
  if (!selectedDog.value) return ''
  if (useProxy.value) {
    return '/camera/stream'
  }
  return `http://${bridgeIp.value || '127.0.0.1'}:8080/stream`
})

function connectStream() {
  if (!selectedDog.value) return
  const dog = dogs.value.find(d => d.id === selectedDog.value)
  if (dog) {
    bridgeIp.value = dog.ip || window.location.hostname || '127.0.0.1'
    connected.value = true
  }
}

onMounted(() => {
  if (dogs.value.length > 0 && !selectedDog.value) {
    const onlineDog = dogs.value.find(d => d.status !== 'offline')
    if (onlineDog) {
      selectedDog.value = onlineDog.id
      connectStream()
    }
  }
})
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-widest text-text-primary">视频监控</h1>
        <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">VIDEO & LIDAR SURVEILLANCE</p>
      </div>
      <div class="flex items-center gap-3">
        <select v-model="selectedDog" @change="connectStream" class="input-tactical !w-auto !py-2 !px-3 text-xs">
          <option value="">-- 选择设备 --</option>
          <option v-for="dog in dogs" :key="dog.id" :value="dog.id">
            {{ dog.name }}
          </option>
        </select>
        <span class="flex items-center gap-2 text-xs font-mono">
          <span class="status-dot" :class="connected ? 'online' : 'offline'"></span>
          <span :class="connected ? 'text-accent-green' : 'text-accent-red'">
            {{ connected ? 'STREAM ACTIVE' : 'NO SIGNAL' }}
          </span>
          <span class="text-text-muted mx-1">|</span>
          <span class="status-dot" :class="wsConnected ? 'online' : 'offline'"></span>
          <span :class="wsConnected ? 'text-accent-green' : 'text-accent-red'">
            WS {{ wsConnected ? 'ON' : 'OFF' }}
          </span>
        </span>
      </div>
    </div>

    <div class="grid grid-cols-3 gap-4">
      <!-- Main video feed -->
      <div class="col-span-2 panel corner-marks" :class="connected ? '' : 'border-pulse'">
        <div class="panel-header">
          <span>前置摄像头</span>
          <div class="flex items-center gap-3">
            <span class="text-[10px] font-mono text-accent-red">
              <span class="inline-block w-2 h-2 bg-accent-red rounded-full mr-1 animate-pulse"></span>
              REC
            </span>
            <span v-if="currentDetections.length > 0" class="text-[10px] font-mono text-accent-yellow">
              {{ currentDetections.length }} DET
            </span>
            <span class="text-[10px] font-mono text-text-muted">WebRTC→MJPEG</span>
          </div>
        </div>
        <div class="relative bg-black aspect-video flex items-center justify-center overflow-hidden">
          <img v-if="streamUrl && connected" :src="streamUrl" class="w-full h-full object-contain" @error="connected = false" @load="connected = true" />
          <DetectionOverlay v-if="connected && currentDetections.length > 0" :detections="currentDetections" />
          <div v-else class="text-center space-y-3">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" class="text-text-muted mx-auto">
              <polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>
            </svg>
            <div class="text-text-muted font-mono text-xs tracking-wider">AWAITING VIDEO SIGNAL...</div>
            <div class="text-text-muted font-mono text-[10px]">
              {{ selectedDog ? (useProxy ? 'Proxy: /camera/stream' : `Source: ${bridgeIp}:8080`) : 'NO DEVICE SELECTED' }}
            </div>
            <div class="text-text-muted font-mono text-[10px] mt-2">
              启动: python3 dogside/webrtc_streamer.py --ip {{ robotIp || 'GO2_IP' }}
            </div>
          </div>

          <!-- Overlay -->
          <div v-if="connected" class="absolute top-3 left-3 text-[10px] font-mono text-accent-cyan/60">
            {{ dogs.find(d => d.id === selectedDog)?.name || 'N/A' }} // {{ new Date().toLocaleTimeString('zh-CN', { hour12: false }) }}
          </div>
        </div>
      </div>

      <!-- Right column: LiDAR + controls -->
      <div class="space-y-4">
        <!-- LiDAR bird's eye view -->
        <div class="panel corner-marks">
          <div class="panel-header">
            <span>LiDAR 鸟瞰</span>
            <span class="text-[10px] font-mono text-text-muted">{{ lidarPoints.length }} PTS</span>
          </div>
          <div class="aspect-square bg-bg-primary relative overflow-hidden">
            <LiDARCanvas :points="lidarPoints" :max-range="10" />
            <div v-if="lidarPoints.length === 0" class="absolute inset-0 flex items-center justify-center bg-bg-primary/80">
              <div class="text-center space-y-2">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" class="text-text-muted mx-auto">
                  <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
                </svg>
                <div class="text-text-muted font-mono text-[10px]">LIDAR STANDBY</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Device list -->
        <div class="panel corner-marks">
          <div class="panel-header">
            <span>设备列表</span>
          </div>
          <div class="panel-body space-y-1">
            <div v-if="dogs.length === 0" class="text-center py-3 space-y-1">
              <div class="text-text-muted font-mono text-[10px]">{{ wsConnected ? '等待设备上线...' : 'WebSocket 未连接' }}</div>
              <div class="text-text-muted font-mono text-[10px]">启动: python3 dds_web_bridge.py</div>
            </div>
            <div v-for="dog in dogs" :key="dog.id"
              class="flex items-center justify-between px-2 py-1.5 text-xs cursor-pointer transition-colors"
              :class="dog.id === selectedDog ? 'bg-accent-cyan/5 text-accent-cyan' : 'text-text-secondary hover:bg-bg-card'"
              @click="selectedDog = dog.id; connectStream()">
              <div class="flex items-center gap-2">
                <span class="status-dot" :class="dog.status === 'offline' ? 'offline' : 'online'"></span>
                <span class="font-medium">{{ dog.name }}</span>
              </div>
              <span class="font-mono text-text-muted">{{ dog.ip }}</span>
            </div>
          </div>
        </div>

        <!-- Bridge IP config -->
        <div class="panel corner-marks">
          <div class="panel-header">
            <span>桥接配置</span>
          </div>
          <div class="panel-body space-y-2">
            <div>
              <label class="block text-[10px] text-text-muted font-mono mb-1">GO2 机器人 IP</label>
              <input v-model="robotIp" class="input-tactical text-xs" placeholder="192.168.123.161" />
            </div>
            <label class="flex items-center gap-2 text-[10px] font-mono text-text-muted cursor-pointer">
              <input type="checkbox" v-model="useProxy" class="accent-accent-cyan" />
              使用 Vite 代理 (同机部署)
            </label>
            <div v-if="!useProxy">
              <label class="block text-[10px] text-text-muted font-mono mb-1">MJPEG 源地址</label>
              <input v-model="bridgeIp" class="input-tactical text-xs" placeholder="192.168.x.x" />
            </div>
            <div class="text-[10px] font-mono text-text-muted pt-2 border-t border-border">
              <template v-if="useProxy">
                Proxy: /camera/stream → localhost:8080
              </template>
              <template v-else>
                MJPEG: http://{{ bridgeIp || 'x.x.x.x' }}:8080/stream<br/>
                Snapshot: http://{{ bridgeIp || 'x.x.x.x' }}:8080/snapshot
              </template>
              <div class="mt-1">WebRTC: webrtc_streamer.py --ip {{ robotIp || 'x.x.x.x' }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
