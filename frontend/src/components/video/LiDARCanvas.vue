<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, computed } from 'vue'

const props = defineProps<{
  points: Array<{ x: number; y: number }>
  maxRange?: number
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const containerRef = ref<HTMLDivElement | null>(null)
const maxRange = computed(() => props.maxRange || 10)
let animId = 0
let resizeObserver: ResizeObserver | null = null

function resize() {
  const canvas = canvasRef.value
  const container = containerRef.value
  if (!canvas || !container) return
  const rect = container.getBoundingClientRect()
  const dpr = window.devicePixelRatio || 1
  canvas.width = rect.width * dpr
  canvas.height = rect.height * dpr
  canvas.style.width = `${rect.width}px`
  canvas.style.height = `${rect.height}px`
  const ctx = canvas.getContext('2d')
  if (ctx) ctx.scale(dpr, dpr)
}

function draw() {
  const canvas = canvasRef.value
  const container = containerRef.value
  if (!canvas || !container) { animId = requestAnimationFrame(draw); return }
  const ctx = canvas.getContext('2d')
  if (!ctx) { animId = requestAnimationFrame(draw); return }

  const dpr = window.devicePixelRatio || 1
  const W = canvas.width / dpr
  const H = canvas.height / dpr
  const cx = W / 2
  const cy = H / 2
  const scale = Math.min(W, H) / (maxRange.value * 2)

  ctx.save()
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  // Clear
  ctx.fillStyle = '#0a0e17'
  ctx.fillRect(0, 0, W, H)

  // Grid circles
  ctx.strokeStyle = '#1a2332'
  ctx.lineWidth = 1
  for (let r = 1; r <= maxRange.value; r += 2) {
    ctx.beginPath()
    ctx.arc(cx, cy, r * scale, 0, Math.PI * 2)
    ctx.stroke()
    ctx.fillStyle = '#374151'
    ctx.font = '9px monospace'
    ctx.fillText(`${r}m`, cx + r * scale + 2, cy - 2)
  }

  // Crosshair
  ctx.strokeStyle = '#1f2937'
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(cx, 0)
  ctx.lineTo(cx, H)
  ctx.moveTo(0, cy)
  ctx.lineTo(W, cy)
  ctx.stroke()

  // Draw points
  for (const p of props.points) {
    const sx = cx - p.y * scale
    const sy = cy - p.x * scale
    const dist = Math.sqrt(p.x * p.x + p.y * p.y)
    const t = Math.min(dist / maxRange.value, 1)

    const r = Math.floor(t * 239 + (1 - t) * 16)
    const g = Math.floor((1 - t) * 185 + t * 68)
    const b = Math.floor((1 - t) * 129 + t * 68)
    const alpha = 0.6 + (1 - t) * 0.4

    ctx.fillStyle = `rgba(${r},${g},${b},${alpha})`
    ctx.beginPath()
    ctx.arc(sx, sy, 1.8, 0, Math.PI * 2)
    ctx.fill()
  }

  // Robot center
  ctx.fillStyle = '#00e5ff'
  ctx.beginPath()
  ctx.arc(cx, cy, 4, 0, Math.PI * 2)
  ctx.fill()

  // Forward direction indicator
  ctx.strokeStyle = '#00e5ff'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.moveTo(cx, cy)
  ctx.lineTo(cx, cy - 12)
  ctx.stroke()

  // Point count
  ctx.fillStyle = '#6b7fa3'
  ctx.font = '10px monospace'
  ctx.fillText(`${props.points.length} PTS`, 8, H - 8)

  ctx.restore()
  animId = requestAnimationFrame(draw)
}

onMounted(() => {
  resize()
  animId = requestAnimationFrame(draw)

  resizeObserver = new ResizeObserver(() => resize())
  if (containerRef.value) {
    resizeObserver.observe(containerRef.value)
  }
})

onUnmounted(() => {
  if (animId) cancelAnimationFrame(animId)
  if (resizeObserver) resizeObserver.disconnect()
})
</script>

<template>
  <div ref="containerRef" class="w-full h-full relative">
    <canvas ref="canvasRef" />
  </div>
</template>
