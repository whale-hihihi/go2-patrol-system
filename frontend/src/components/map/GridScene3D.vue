<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, toRaw } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

export interface DogMarkerData {
  id: string
  name: string
  x: number
  y: number
  yaw: number
  status: string
}

export interface RouteData {
  id: string
  waypoints: { x: number; y: number }[]
  color: string
}

const props = withDefaults(defineProps<{
  gridSpacing?: number
  gridSize?: number
  dogs?: DogMarkerData[]
  routes?: RouteData[]
  editable?: boolean
}>(), {
  gridSpacing: 2,
  gridSize: 20,
  dogs: () => [],
  routes: () => [],
  editable: false,
})

const emit = defineEmits<{
  'grid-click': [x: number, y: number]
  'grid-right-click': [x: number, y: number]
}>()

const containerRef = ref<HTMLDivElement>()
let renderer: THREE.WebGLRenderer
let scene: THREE.Scene
let camera: THREE.PerspectiveCamera
let controls: OrbitControls
let animId = 0

// Dog markers: id → Group
const dogGroups = new Map<string, THREE.Group>()
// Route objects: id → { line, spheres[], labels[] }
const routeObjects = new Map<string, { group: THREE.Group }>()

// Invisible ground plane for raycasting
let groundPlane: THREE.Mesh

function createTextSprite(text: string, color = '#ffffff', fontSize = 48): THREE.Sprite {
  const canvas = document.createElement('canvas')
  const ctx = canvas.getContext('2d')!
  canvas.width = 256
  canvas.height = 64
  ctx.font = `bold ${fontSize}px Rajdhani, monospace`
  ctx.fillStyle = color
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(text, 128, 32)
  const texture = new THREE.CanvasTexture(canvas)
  texture.minFilter = THREE.LinearFilter
  const mat = new THREE.SpriteMaterial({ map: texture, depthTest: false })
  const sprite = new THREE.Sprite(mat)
  sprite.scale.set(2, 0.5, 1)
  return sprite
}

function createDogMarker(dog: DogMarkerData): THREE.Group {
  const group = new THREE.Group()
  const isOnline = dog.status !== 'offline'
  const color = new THREE.Color(isOnline ? 0x00e5ff : 0xff1744)

  // Body cylinder
  const bodyGeo = new THREE.CylinderGeometry(0.3, 0.4, 0.5, 8)
  const bodyMat = new THREE.MeshPhongMaterial({ color, emissive: color, emissiveIntensity: 0.3, transparent: true, opacity: 0.85 })
  const body = new THREE.Mesh(bodyGeo, bodyMat)
  body.position.y = 0.25
  group.add(body)

  // Direction cone
  const coneGeo = new THREE.ConeGeometry(0.15, 0.4, 6)
  const coneMat = new THREE.MeshPhongMaterial({ color: 0xffffff, emissive: color, emissiveIntensity: 0.5 })
  const cone = new THREE.Mesh(coneGeo, coneMat)
  cone.position.set(0, 0.25, -0.45)
  cone.rotation.x = -Math.PI / 2
  group.add(cone)

  // Glow ring
  const ringGeo = new THREE.RingGeometry(0.5, 0.65, 16)
  const ringMat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.2, side: THREE.DoubleSide })
  const ring = new THREE.Mesh(ringGeo, ringMat)
  ring.rotation.x = -Math.PI / 2
  ring.position.y = 0.01
  group.add(ring)

  // Name label
  const label = createTextSprite(dog.name, isOnline ? '#00e5ff' : '#ff1744', 40)
  label.position.y = 1.0
  group.add(label)

  group.position.set(dog.x, 0, dog.y)
  group.rotation.y = dog.yaw || 0

  group.userData = { dogId: dog.id }
  return group
}

function createRouteLine(route: RouteData): THREE.Group {
  const group = new THREE.Group()
  const color = new THREE.Color(route.color)
  const wps = route.waypoints

  if (wps.length >= 2) {
    const points = wps.map(wp => new THREE.Vector3(wp.x, 0.05, wp.y))
    const lineGeo = new THREE.BufferGeometry().setFromPoints(points)
    const lineMat = new THREE.LineDashedMaterial({
      color,
      dashSize: 0.3,
      gapSize: 0.15,
      linewidth: 1,
    })
    const line = new THREE.Line(lineGeo, lineMat)
    line.computeLineDistances()
    group.add(line)
  }

  // Waypoint spheres
  wps.forEach((wp, i) => {
    const sphereGeo = new THREE.SphereGeometry(0.2, 12, 8)
    const sphereMat = new THREE.MeshPhongMaterial({
      color,
      transparent: true,
      opacity: 0.7,
      emissive: color,
      emissiveIntensity: 0.2,
    })
    const sphere = new THREE.Mesh(sphereGeo, sphereMat)
    sphere.position.set(wp.x, 0.2, wp.y)
    group.add(sphere)

    // Index label
    const label = createTextSprite(String(i + 1), '#ffffff', 44)
    label.position.set(wp.x, 0.8, wp.y)
    label.scale.set(0.8, 0.2, 1)
    group.add(label)
  })

  return group
}

function syncDogs() {
  const currentIds = new Set(props.dogs.map(d => d.id))

  // Remove dogs not in props
  for (const [id, group] of dogGroups) {
    if (!currentIds.has(id)) {
      scene.remove(group)
      group.traverse(obj => {
        if (obj instanceof THREE.Mesh) {
          obj.geometry.dispose()
          ;(obj.material as THREE.Material).dispose()
        }
      })
      dogGroups.delete(id)
    }
  }

  // Add or update dogs
  for (const dog of props.dogs) {
    let group = dogGroups.get(dog.id)
    if (!group) {
      group = createDogMarker(dog)
      scene.add(group)
      dogGroups.set(dog.id, group)
    }
    // Update position
    group.position.set(dog.x, 0, dog.y)
    group.rotation.y = dog.yaw || 0
  }
}

function syncRoutes() {
  const currentIds = new Set(props.routes.map(r => r.id))

  for (const [id, obj] of routeObjects) {
    if (!currentIds.has(id)) {
      scene.remove(obj.group)
      obj.group.traverse(child => {
        if (child instanceof THREE.Mesh) {
          child.geometry.dispose()
          ;(child.material as THREE.Material).dispose()
        }
      })
      routeObjects.delete(id)
    }
  }

  for (const route of props.routes) {
    let existing = routeObjects.get(route.id)
    if (existing) {
      scene.remove(existing.group)
      existing.group.traverse(child => {
        if (child instanceof THREE.Mesh) {
          child.geometry.dispose()
          ;(child.material as THREE.Material).dispose()
        }
      })
    }
    const group = createRouteLine(route)
    scene.add(group)
    routeObjects.set(route.id, { group })
  }
}

watch(() => props.dogs, () => syncDogs(), { deep: true })
watch(() => props.routes, () => syncRoutes(), { deep: true })

function handleClick(event: MouseEvent) {
  if (!renderer || !camera) return
  const rect = renderer.domElement.getBoundingClientRect()
  const mouse = new THREE.Vector2(
    ((event.clientX - rect.left) / rect.width) * 2 - 1,
    -((event.clientY - rect.top) / rect.height) * 2 + 1
  )
  const raycaster = new THREE.Raycaster()
  raycaster.setFromCamera(mouse, camera)
  const intersects = raycaster.intersectObject(groundPlane)
  if (intersects.length > 0) {
    const p = intersects[0].point
    emit('grid-click', Math.round(p.x * 10) / 10, Math.round(p.z * 10) / 10)
  }
}

function handleRightClick(event: MouseEvent) {
  event.preventDefault()
  if (!renderer || !camera) return
  const rect = renderer.domElement.getBoundingClientRect()
  const mouse = new THREE.Vector2(
    ((event.clientX - rect.left) / rect.width) * 2 - 1,
    -((event.clientY - rect.top) / rect.height) * 2 + 1
  )
  const raycaster = new THREE.Raycaster()
  raycaster.setFromCamera(mouse, camera)
  const intersects = raycaster.intersectObject(groundPlane)
  if (intersects.length > 0) {
    const p = intersects[0].point
    emit('grid-right-click', Math.round(p.x * 10) / 10, Math.round(p.z * 10) / 10)
  }
}

function animate() {
  animId = requestAnimationFrame(animate)
  controls.update()
  renderer.render(scene, camera)
}

onMounted(() => {
  if (!containerRef.value) return

  // Scene
  scene = new THREE.Scene()
  scene.background = new THREE.Color(0x0a0f1a)

  // Camera (isometric-ish view)
  const aspect = containerRef.value.clientWidth / containerRef.value.clientHeight
  camera = new THREE.PerspectiveCamera(50, aspect, 0.1, 200)
  camera.position.set(18, 18, 18)
  camera.lookAt(0, 0, 0)

  // Renderer
  renderer = new THREE.WebGLRenderer({ antialias: true })
  renderer.setSize(containerRef.value.clientWidth, containerRef.value.clientHeight)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  containerRef.value.appendChild(renderer.domElement)

  // Controls
  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.08
  controls.minDistance = 5
  controls.maxDistance = 80
  controls.maxPolarAngle = Math.PI / 2.1
  controls.target.set(0, 0, 0)

  // Lights
  const ambient = new THREE.AmbientLight(0x667799, 1.8)
  scene.add(ambient)
  const dirLight = new THREE.DirectionalLight(0xffffff, 1.0)
  dirLight.position.set(10, 20, 10)
  scene.add(dirLight)

  // Grid - bright enough to see clearly
  const size = props.gridSize * 2
  const divisions = size / props.gridSpacing
  const grid = new THREE.GridHelper(size, divisions, 0x2a4a70, 0x1a3050)
  scene.add(grid)

  // Axes
  const axisLen = props.gridSize * 0.6
  // X axis (red)
  const xMat = new THREE.LineBasicMaterial({ color: 0xff1744 })
  const xGeo = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(0, 0.02, 0),
    new THREE.Vector3(axisLen, 0.02, 0),
  ])
  scene.add(new THREE.Line(xGeo, xMat))
  const xLabel = createTextSprite('X', '#ff1744', 44)
  xLabel.position.set(axisLen + 1, 0.3, 0)
  xLabel.scale.set(1, 0.25, 1)
  scene.add(xLabel)

  // Y axis (green, maps to Three.js Z)
  const yMat = new THREE.LineBasicMaterial({ color: 0x00e676 })
  const yGeo = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(0, 0.02, 0),
    new THREE.Vector3(0, 0.02, axisLen),
  ])
  scene.add(new THREE.Line(yGeo, yMat))
  const yLabel = createTextSprite('Y', '#00e676', 44)
  yLabel.position.set(0, 0.3, axisLen + 1)
  yLabel.scale.set(1, 0.25, 1)
  scene.add(yLabel)

  // Origin marker
  const originGeo = new THREE.SphereGeometry(0.1, 8, 6)
  const originMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
  scene.add(new THREE.Mesh(originGeo, originMat))

  // Scale ticks along axes
  for (let i = props.gridSpacing; i <= axisLen; i += props.gridSpacing) {
    const tickGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(i, 0.02, -0.15),
      new THREE.Vector3(i, 0.02, 0.15),
    ])
    scene.add(new THREE.Line(tickGeo, new THREE.LineBasicMaterial({ color: 0x4a6a8a })))

    const tickGeoY = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(-0.15, 0.02, i),
      new THREE.Vector3(0.15, 0.02, i),
    ])
    scene.add(new THREE.Line(tickGeoY, new THREE.LineBasicMaterial({ color: 0x4a6a8a })))

    if (i % (props.gridSpacing * 2) === 0) {
      const xt = createTextSprite(`${i}m`, '#7799bb', 32)
      xt.position.set(i, 0.1, -0.8)
      xt.scale.set(1, 0.25, 1)
      scene.add(xt)

      const yt = createTextSprite(`${i}m`, '#7799bb', 32)
      yt.position.set(-0.8, 0.1, i)
      yt.scale.set(1, 0.25, 1)
      scene.add(yt)
    }
  }

  // Ground plane for raycasting (invisible)
  const planeGeo = new THREE.PlaneGeometry(size, size)
  const planeMat = new THREE.MeshBasicMaterial({ visible: false })
  groundPlane = new THREE.Mesh(planeGeo, planeMat)
  groundPlane.rotation.x = -Math.PI / 2
  scene.add(groundPlane)

  // Initial sync
  syncDogs()
  syncRoutes()

  // Resize
  const ro = new ResizeObserver(() => {
    if (!containerRef.value) return
    const w = containerRef.value.clientWidth
    const h = containerRef.value.clientHeight
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
  })
  ro.observe(containerRef.value)

  animate()
})

// Direct position update (bypasses Vue reactivity for smooth animation)
function setDogPosition(id: string, x: number, y: number, yaw: number) {
  const group = dogGroups.get(id)
  if (group) {
    group.position.set(x, 0, y)
    group.rotation.y = yaw
  }
}

defineExpose({ setDogPosition })

onUnmounted(() => {
  cancelAnimationFrame(animId)
  renderer?.dispose()
})
</script>

<template>
  <div ref="containerRef" class="w-full h-full relative" @click="handleClick" @contextmenu="handleRightClick">
    <!-- Scale legend -->
    <div class="absolute bottom-3 left-3 z-10 pointer-events-none">
      <div class="px-3 py-1.5 text-[10px] font-mono text-text-muted bg-bg-primary/80 border border-border backdrop-blur-sm">
        <div class="flex items-center gap-2">
          <div class="w-8 h-0.5 bg-accent-cyan/40"></div>
          <span>网格: {{ gridSpacing }}m</span>
        </div>
        <div v-if="editable" class="mt-1 text-accent-cyan/60">左键添加航点 / 右键删除</div>
      </div>
    </div>
    <!-- Axis legend -->
    <div class="absolute top-3 right-3 z-10 pointer-events-none">
      <div class="px-3 py-1.5 text-[10px] font-mono bg-bg-primary/80 border border-border backdrop-blur-sm space-y-0.5">
        <div class="flex items-center gap-2"><span class="w-2 h-0.5 bg-[#ff1744] inline-block"></span><span class="text-[#ff1744]">X 轴</span></div>
        <div class="flex items-center gap-2"><span class="w-2 h-0.5 bg-[#00e676] inline-block"></span><span class="text-[#00e676]">Y 轴</span></div>
      </div>
    </div>
  </div>
</template>
