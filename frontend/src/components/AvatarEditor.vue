<script setup>
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { EditPen } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: { type: File, default: null },
  disabled: Boolean,
  active: { type: Boolean, default: true },
})
const emit = defineEmits(['update:modelValue'])
const maxAvatarSize = 5 * 1024 * 1024
const avatarInputRef = ref()
const previewUrl = ref('')
const cropOpen = ref(false)
const cropLoading = ref(false)
const cropSourceUrl = ref('')
const cropImage = shallowRef(null)
const cropViewportRef = ref(null)
const cropViewportSize = ref(0)
const cropZoom = ref(1)
const cropOffset = ref({ x: 0, y: 0 })
const cropDrag = ref(null)
const cropScale = computed(() => {
  if (!cropImage.value || !cropViewportSize.value) return 0
  const size = cropViewportSize.value
  return Math.max(size / cropImage.value.naturalWidth, size / cropImage.value.naturalHeight) * cropZoom.value
})
const cropImageStyle = computed(() => ({
  width: `${(cropImage.value?.naturalWidth || 0) * cropScale.value}px`,
  height: `${(cropImage.value?.naturalHeight || 0) * cropScale.value}px`,
  left: `calc(50% + ${cropOffset.value.x}px)`,
  top: `calc(50% + ${cropOffset.value.y}px)`,
}))

function closeCrop() {
  cropOpen.value = false
  cropLoading.value = false
  cropDrag.value = null
  cropImage.value = null
  if (cropSourceUrl.value) URL.revokeObjectURL(cropSourceUrl.value)
  cropSourceUrl.value = ''
}

watch(cropOpen, (open) => {
  if (!open && cropSourceUrl.value) closeCrop()
})

watch(() => props.active, (active) => {
  if (!active) closeCrop()
})
onBeforeUnmount(closeCrop)

watch(() => props.modelValue, (file, _, onCleanup) => {
  previewUrl.value = file ? URL.createObjectURL(file) : ''
  const url = previewUrl.value
  if (url) onCleanup(() => URL.revokeObjectURL(url))
}, { immediate: true })

watch(cropViewportRef, (viewport, _, onCleanup) => {
  if (!viewport) {
    cropViewportSize.value = 0
    return
  }
  const observer = new ResizeObserver(() => {
    cropViewportSize.value = viewport.clientWidth
    clampCropOffset()
  })
  observer.observe(viewport)
  cropViewportSize.value = viewport.clientWidth
  onCleanup(() => observer.disconnect())
}, { flush: 'post' })

function clampCropOffset() {
  if (!cropImage.value || !cropViewportSize.value) return
  const size = cropViewportSize.value
  const maxX = Math.max(0, (cropImage.value.naturalWidth * cropScale.value - size) / 2)
  const maxY = Math.max(0, (cropImage.value.naturalHeight * cropScale.value - size) / 2)
  cropOffset.value = {
    x: Math.max(-maxX, Math.min(maxX, cropOffset.value.x)),
    y: Math.max(-maxY, Math.min(maxY, cropOffset.value.y)),
  }
}

watch(cropZoom, () => clampCropOffset())

function wheelCrop(event) {
  if (!cropImage.value || !cropViewportSize.value || cropLoading.value) return
  const previousScale = cropScale.value
  const direction = Math.sign(event.deltaY)
  if (!direction) return
  const nextZoom = Math.max(1, Math.min(3, cropZoom.value * (direction > 0 ? 0.9 : 1.1)))
  if (nextZoom === cropZoom.value) return
  const rect = cropViewportRef.value.getBoundingClientRect()
  const pointerX = event.clientX - rect.left - rect.width / 2
  const pointerY = event.clientY - rect.top - rect.height / 2
  cropZoom.value = nextZoom
  const scaleRatio = cropScale.value / previousScale
  cropOffset.value = {
    x: pointerX - (pointerX - cropOffset.value.x) * scaleRatio,
    y: pointerY - (pointerY - cropOffset.value.y) * scaleRatio,
  }
  clampCropOffset()
}

function startCropDrag(event) {
  if (!cropImage.value || cropLoading.value || event.button !== 0) return
  event.currentTarget.setPointerCapture(event.pointerId)
  cropDrag.value = { pointerId: event.pointerId, clientX: event.clientX, clientY: event.clientY, x: cropOffset.value.x, y: cropOffset.value.y }
}

function moveCropDrag(event) {
  if (cropDrag.value?.pointerId !== event.pointerId) return
  cropOffset.value = {
    x: cropDrag.value.x + event.clientX - cropDrag.value.clientX,
    y: cropDrag.value.y + event.clientY - cropDrag.value.clientY,
  }
  clampCropOffset()
}

function stopCropDrag(event) {
  if (cropDrag.value?.pointerId === event.pointerId) cropDrag.value = null
}

async function selectAvatar(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file || props.disabled || !props.active) return
  const extensions = ['png', 'jpg', 'jpeg', 'gif', 'webp']
  const extension = file.name.split('.').pop()?.toLowerCase()
  if (!file.type.startsWith('image/') || !extensions.includes(extension)) {
    ElMessage.warning('请选择 PNG、JPG、GIF 或 WebP 图片。')
    return
  }
  if (!file.size || file.size > maxAvatarSize) {
    ElMessage.warning('请选择不超过 5 MB 的非空图片。')
    return
  }
  closeCrop()
  cropLoading.value = true
  cropSourceUrl.value = URL.createObjectURL(file)
  const sourceUrl = cropSourceUrl.value
  try {
    const image = new Image()
    image.src = sourceUrl
    await image.decode()
    if (!props.active || sourceUrl !== cropSourceUrl.value) return
    if (!image.naturalWidth || !image.naturalHeight) throw new Error('Invalid image')
    cropImage.value = image
    cropZoom.value = 1
    cropOffset.value = { x: 0, y: 0 }
    cropOpen.value = true
  } catch {
    if (sourceUrl !== cropSourceUrl.value) return
    closeCrop()
    ElMessage.error('图片无法打开，请更换图片重试。')
  } finally {
    if (sourceUrl === cropSourceUrl.value) cropLoading.value = false
  }
}

async function confirmCrop() {
  if (!cropImage.value || !cropViewportSize.value || cropLoading.value || props.disabled || !props.active) return
  const sourceUrl = cropSourceUrl.value
  cropLoading.value = true
  try {
    const size = cropViewportSize.value
    const sourceSize = size / cropScale.value
    const canvas = document.createElement('canvas')
    canvas.width = 512
    canvas.height = 512
    const context = canvas.getContext('2d')
    if (!context) throw new Error('Canvas unavailable')
    context.drawImage(
      cropImage.value,
      (cropImage.value.naturalWidth - sourceSize) / 2 - cropOffset.value.x / cropScale.value,
      (cropImage.value.naturalHeight - sourceSize) / 2 - cropOffset.value.y / cropScale.value,
      sourceSize, sourceSize, 0, 0, 512, 512,
    )
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
    if (!props.active || props.disabled || sourceUrl !== cropSourceUrl.value) return
    if (!blob || blob.size > maxAvatarSize) throw new Error('Crop failed')
    emit('update:modelValue', new File([blob], 'avatar.png', { type: 'image/png' }))
    closeCrop()
  } catch {
    if (sourceUrl === cropSourceUrl.value) ElMessage.error('裁剪失败，请重试。')
  } finally {
    if (sourceUrl === cropSourceUrl.value) cropLoading.value = false
  }
}
</script>

<template>
  <div class="avatar-preview-wrap">
    <slot :preview-url="previewUrl" />
    <button type="button" class="avatar-edit-button" :disabled="disabled || !active || cropLoading"
      aria-label="选择本地图片更换头像" @click="avatarInputRef?.click()">
      <el-icon :size="18" aria-hidden="true"><EditPen /></el-icon>
      <span>编辑</span>
    </button>
    <input ref="avatarInputRef" class="avatar-file-input" type="file" accept=".png,.jpg,.jpeg,.gif,.webp"
      tabindex="-1" aria-label="选择头像图片" :disabled="disabled || !active || cropLoading" @change="selectAvatar" />
  </div>

  <el-dialog v-model="cropOpen" class="avatar-crop-dialog" title="调整头像" width="min(460px, 94vw)"
    append-to-body destroy-on-close :close-on-click-modal="false" :close-on-press-escape="!cropLoading"
    :show-close="!cropLoading" @close="closeCrop">
    <p class="avatar-crop-tip">拖动调整位置，滚动鼠标滚轮缩放图片</p>
    <div class="avatar-crop-stage">
      <div ref="cropViewportRef" class="avatar-crop-viewport" :class="{ 'is-dragging': cropDrag }" @pointerdown="startCropDrag" @pointermove="moveCropDrag" @pointerup="stopCropDrag" @pointercancel="stopCropDrag" @lostpointercapture="stopCropDrag" @wheel.prevent="wheelCrop">
        <img v-if="cropImage" :src="cropSourceUrl" :style="cropImageStyle" alt="待裁剪的图片" draggable="false" />
        <div class="avatar-crop-mask" aria-hidden="true"></div>
      </div>
    </div>
    <div class="avatar-crop-controls">
      <div class="avatar-crop-controls-heading"><span>图片缩放</span><span class="avatar-crop-percent">{{ Math.round(cropZoom * 100) }}%</span></div>
      <div class="avatar-crop-zoom"><span aria-hidden="true">-</span><el-slider v-model="cropZoom" :min="1" :max="3" :step="0.01" :show-tooltip="false" aria-label="头像缩放" /><span aria-hidden="true">+</span></div>
    </div>
    <template #footer><el-button :disabled="cropLoading" @click="closeCrop">取消</el-button><el-button type="primary" :loading="cropLoading" :disabled="!cropViewportSize || disabled" @click="confirmCrop">使用此头像</el-button></template>
  </el-dialog>
</template>
