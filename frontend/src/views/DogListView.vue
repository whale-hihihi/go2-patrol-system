<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useDogsStore } from '@/stores/dogs'
import { statusLabel, statusColor, formatTime } from '@/composables/useDemoData'

const router = useRouter()
const dogsStore = useDogsStore()
const dogs = computed(() => dogsStore.dogs)

const showAddForm = ref(false)
const newName = ref('')
const newSerial = ref('')
const newIp = ref('')

async function handleAdd() {
  if (!newName.value.trim()) return
  try {
    await dogsStore.addDog({
      name: newName.value.trim(),
      serial_number: newSerial.value.trim() || undefined,
      ip_address: newIp.value.trim() || undefined,
    })
    showAddForm.value = false
    newName.value = ''
    newSerial.value = ''
    newIp.value = ''
  } catch (e) {
    console.error('添加设备失败', e)
  }
}

async function handleRemove(id: string) {
  if (!confirm('确认删除该设备？')) return
  try {
    await dogsStore.removeDog(id)
  } catch (e) {
    console.error('删除设备失败', e)
  }
}
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-widest text-text-primary">机器狗管理</h1>
        <p class="text-xs text-text-muted font-mono tracking-wider mt-0.5">UNIT MANAGEMENT</p>
      </div>
      <button class="btn-tactical primary" @click="showAddForm = !showAddForm">
        {{ showAddForm ? '取消' : '+ 添加设备' }}
      </button>
    </div>

    <!-- Add dog form -->
    <div v-if="showAddForm" class="panel corner-marks">
      <div class="panel-header">
        <span>添加新设备</span>
        <span class="text-[10px] font-mono text-text-muted">REGISTER NEW UNIT</span>
      </div>
      <div class="panel-body">
        <div class="grid grid-cols-3 gap-4">
          <div>
            <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase">设备代号 *</label>
            <input v-model="newName" class="input-tactical" placeholder="GO2-Bravo" />
          </div>
          <div>
            <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase">序列号</label>
            <input v-model="newSerial" class="input-tactical" placeholder="GO2-EDU-002" />
          </div>
          <div>
            <label class="block text-xs text-text-secondary mb-2 tracking-wider uppercase">IP 地址</label>
            <input v-model="newIp" class="input-tactical" placeholder="192.168.123.162" />
          </div>
        </div>
        <div class="flex gap-3 mt-4">
          <button class="btn-tactical primary" @click="handleAdd">注册设备</button>
          <button class="btn-tactical" @click="showAddForm = false">取消</button>
        </div>
      </div>
    </div>

    <!-- Dog list -->
    <div class="panel corner-marks">
      <div class="panel-header">
        <span>设备列表</span>
        <span class="text-[10px] font-mono text-text-muted">{{ dogs.length }} UNITS REGISTERED</span>
      </div>
      <div class="overflow-x-auto">
        <table class="data-table">
          <thead>
            <tr>
              <th>代号</th>
              <th>状态</th>
              <th>电量</th>
              <th>位置</th>
              <th>速度</th>
              <th>温度</th>
              <th>IP</th>
              <th>最后通信</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="dog in dogs" :key="dog.id">
              <td class="font-bold tracking-wide cursor-pointer hover:text-accent-cyan" @click="router.push(`/dogs/${dog.id}`)">{{ dog.name }}</td>
              <td>
                <span class="flex items-center gap-2">
                  <span class="status-dot" :class="dog.status === 'offline' ? 'offline' : dog.status === 'charging' ? 'warning' : 'online'"></span>
                  <span :class="statusColor(dog.status)">{{ statusLabel(dog.status) }}</span>
                </span>
              </td>
              <td>
                <div class="flex items-center gap-2">
                  <div class="w-16 h-1 bg-bg-primary rounded-full overflow-hidden">
                    <div class="h-full rounded-full"
                      :class="dog.battery > 50 ? 'bg-accent-green' : dog.battery > 20 ? 'bg-accent-yellow' : 'bg-accent-red'"
                      :style="{ width: dog.battery + '%' }"></div>
                  </div>
                  <span class="font-mono text-xs">{{ dog.battery }}%</span>
                </div>
              </td>
              <td class="font-mono text-xs">({{ dog.position.x.toFixed(1) }}, {{ dog.position.y.toFixed(1) }})</td>
              <td class="font-mono text-xs">{{ dog.speed.toFixed(1) }} m/s</td>
              <td class="font-mono text-xs">{{ dog.temperature }}°C</td>
              <td class="font-mono text-xs text-text-secondary">{{ dog.ip }}</td>
              <td class="font-mono text-[10px] text-text-secondary">{{ formatTime(dog.lastSeen) }}</td>
              <td>
                <div class="flex gap-2">
                  <button @click="router.push(`/dogs/${dog.id}`)" class="text-[10px] font-mono text-accent-cyan hover:underline">控制</button>
                  <button @click="handleRemove(dog.id)" class="text-[10px] font-mono text-accent-red hover:underline">删除</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="dogs.length === 0" class="text-center text-text-muted text-xs py-6 font-mono">
          NO UNITS REGISTERED — CLICK "+ 添加设备" TO REGISTER
        </div>
      </div>
    </div>
  </div>
</template>
