<script setup>
import { onBeforeUnmount, reactive, ref } from 'vue'
import { Upload } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { clearLogin } from '@/auth/session'

const open = defineModel({ type: Boolean, required: true })
const emit = defineEmits(['added', 'forbidden'])
const router = useRouter()
const form = reactive({})
const timeOptions = {
  valueFormat: 'HH:mm:ss',
  format: 'HH:mm',
  editable: false,
  popperClass: 'lab-add-time-popper',
}
const posterInput = ref(null)
const posterFile = ref(null)
const posterPreview = ref('')
const posterError = ref('')
const posterAccept = '.png,.jpg,.jpeg,.gif,.webp'
const saving = ref(false)
let submitRequest

function clearPoster() {
  if (posterPreview.value) URL.revokeObjectURL(posterPreview.value)
  posterFile.value = null
  posterPreview.value = ''
}

function choosePoster(event) {
  const file = event.target.files?.[0]
  clearPoster()
  posterError.value = ''
  if (file && !/\.(png|jpe?g|gif|webp)$/i.test(file.name)) {
    event.target.value = ''
    posterError.value = '请选择 PNG、JPG、GIF 或 WebP 图片。'
    return
  }
  if (!file) return
  posterFile.value = file
  posterPreview.value = URL.createObjectURL(file)
}

function onPosterPreviewError(event) {
  if (!posterPreview.value || event.currentTarget.src !== posterPreview.value) return
  clearPoster()
  if (posterInput.value) posterInput.value.value = ''
  posterError.value = '无法读取这张图片，请重新选择。'
}

function resetForm() {
  clearPoster()
  posterError.value = ''
  if (posterInput.value) posterInput.value.value = ''
  Object.assign(form, {
    labName: '',
    location: '',
    capacity: '',
    openTime: '09:00:00',
    closeTime: '21:00:00',
    description: '',
    status: 'open',
  })
}

async function addLab() {
  if (saving.value || !open.value) return
  const labName = form.labName.trim()
  const location = form.location.trim()
  if (!labName || !location) return ElMessage.warning('请填写实验室名称和位置。')
  const capacityText = form.capacity.trim()
  const capacity = Number(capacityText)
  if (!/^\d+$/.test(capacityText) || !Number.isSafeInteger(capacity) || capacity > 2147483647) {
    return ElMessage.warning('请输入有效的容量人数。')
  }
  if (!form.openTime || !form.closeTime) return ElMessage.warning('请选择开始时间和结束时间。')
  if (posterError.value) return ElMessage.warning(posterError.value)

  const token = localStorage.getItem('token')
  if (!token) {
    ElMessage.warning('请先登录。')
    return router.replace({ name: 'login' })
  }

  const body = new FormData()
  body.append('request', JSON.stringify({
    labName,
    location,
    capacity,
    openTime: form.openTime,
    closeTime: form.closeTime,
    description: form.description.trim(),
    status: form.status,
  }))
  if (posterFile.value) body.append('poster', posterFile.value)

  const controller = new AbortController()
  submitRequest = controller
  saving.value = true
  try {
    const response = await fetch('/api/lab/add', {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
      body,
      signal: controller.signal,
    })
    const result = await response.json().catch(() => null)
    if (controller.signal.aborted || localStorage.getItem('token') !== token) return
    if (response.status === 401) {
      clearLogin()
      open.value = false
      ElMessage.warning('登录已失效，请重新登录。')
      await router.replace({ name: 'login' })
      return
    }
    if (response.status === 403) {
      open.value = false
      emit('forbidden')
      ElMessage.warning('只有管理员可以添加实验室。')
      return
    }
    if (!response.ok || result?.status !== 200) {
      ElMessage.error(result?.detail === 'lab already exists'
        ? '同一位置已存在同名实验室。'
        : response.status === 422 ? '提交内容未通过接口校验。' : '添加实验室失败，请稍后重试。')
      return
    }
    open.value = false
    ElMessage.success('实验室已添加。')
    emit('added')
  } catch {
    if (!controller.signal.aborted) ElMessage.error('无法提交，请检查网络后重试。')
  } finally {
    saving.value = false
    submitRequest = undefined
  }
}

resetForm()
onBeforeUnmount(() => {
  submitRequest?.abort()
  clearPoster()
})
</script>

<template>
  <el-dialog
    v-model="open"
    title="添加实验室"
    class="lab-add-dialog"
    width="min(820px, 94vw)"
    append-to-body
    draggable
    :show-close="false"
    :close-on-click-modal="false"
    :close-on-press-escape="!saving"
    @closed="resetForm"
  >
    <el-form :model="form" :disabled="saving" label-position="top" class="lab-add-form" @submit.prevent="addLab">
      <el-form-item label="实验室名称">
        <el-input v-model="form.labName" placeholder="输入实验室名称" maxlength="50" />
      </el-form-item>
      <el-form-item label="位置">
        <el-input v-model="form.location" placeholder="例如：工程楼 A302" maxlength="100" />
      </el-form-item>
      <div class="lab-add-poster">
        <label class="lab-add-poster-label" for="lab-add-poster-input">海报</label>
        <div class="lab-add-poster-picker" :class="{ 'is-disabled': saving }">
          <input id="lab-add-poster-input" ref="posterInput" type="file" :accept="posterAccept" :disabled="saving" :aria-label="posterPreview ? '更换海报' : '选择海报'" @change="choosePoster" />
          <img v-if="posterPreview" :key="posterPreview" class="lab-add-poster-preview" :src="posterPreview" alt="所选海报预览" @error="onPosterPreviewError" />
          <template v-else>
            <el-icon aria-hidden="true"><Upload /></el-icon>
            <span>选择海报</span>
          </template>
        </div>
        <p v-if="posterError" class="lab-add-poster-error" role="alert">{{ posterError }}</p>
      </div>
      <el-form-item label="容量（人）">
        <el-input v-model="form.capacity" inputmode="numeric" placeholder="输入人数" maxlength="10" />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="form.status" popper-class="lab-add-status-popper">
          <el-option label="开放" value="open" />
          <el-option label="暂停开放" value="closed" />
          <el-option label="维修中" value="maintenance" />
        </el-select>
      </el-form-item>
      <div class="lab-add-time-row" @selectstart.prevent>
        <el-form-item label="开始时间" class="lab-add-time-field">
          <el-time-picker v-model="form.openTime" v-bind="timeOptions" />
        </el-form-item>
        <el-form-item label="结束时间" class="lab-add-time-field">
          <el-time-picker v-model="form.closeTime" v-bind="timeOptions" />
        </el-form-item>
      </div>
      <el-form-item label="介绍" class="lab-add-description">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="介绍实验室的用途或设备" />
      </el-form-item>
    </el-form>
    <template #footer>
      <div class="lab-add-footer">
        <el-button :disabled="saving" @click="open = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="addLab">确定</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
:global(.lab-add-dialog), :global(.lab-add-status-popper), :global(.lab-add-time-popper) {
  --el-color-primary: #28754e;
  --el-color-primary-light-3: #39875c;
  --el-color-primary-light-5: #74ac8b;
  --el-color-primary-light-7: #b8d9c2;
  --el-color-primary-light-9: #eaf5ee;
}
:global(.lab-add-dialog.el-dialog) {
  --el-dialog-padding-primary: 12px;
  border-radius: 16px;
  padding: clamp(14px, 2.4vw, 22px);
}
.lab-add-form {
  --lab-add-control-height: 36px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px 14px;
  align-items: start;
}
.lab-add-form :deep(.el-form-item) { min-width: 0; margin: 0; }
.lab-add-form :deep(.el-form-item__label), .lab-add-poster-label {
  display: block;
  margin-bottom: 4px;
  color: #344d40;
  font-size: 14px;
  font-weight: 650;
  line-height: 20px;
}
.lab-add-form :deep(:is(.el-date-editor, .el-select)) { width: 100%; }
.lab-add-form :deep(:is(.el-input__wrapper, .el-select__wrapper, .el-textarea__inner)) {
  border-radius: 8px;
  --el-input-border-color: #dce9df;
}
.lab-add-form :deep(.el-date-editor) { --el-input-height: var(--lab-add-control-height); }
.lab-add-form :deep(:is(.el-input__wrapper, .el-select__wrapper)) { min-height: var(--lab-add-control-height); }
:global(.lab-add-dialog .lab-add-time-field .el-input__inner) {
  -webkit-user-select: none;
  user-select: none;
  caret-color: transparent;
  cursor: pointer;
}
:global(.lab-add-time-field .el-input__inner::selection) { background: transparent; color: inherit; }
:global(.lab-add-time-popper) {
  --lab-add-time-row-height: 32px;
  -webkit-user-select: none;
  user-select: none;
}
:global(.lab-add-time-popper .el-time-spinner__wrapper) {
  height: calc(3 * var(--lab-add-time-row-height));
  max-height: calc(3 * var(--lab-add-time-row-height));
}
:global(.lab-add-time-popper .el-time-spinner__wrapper .el-scrollbar__wrap) {
  overscroll-behavior: contain;
}
:global(.lab-add-time-popper .el-time-spinner__list::before),
:global(.lab-add-time-popper .el-time-spinner__list::after) {
  height: var(--lab-add-time-row-height);
}
.lab-add-time-row {
  grid-column: 1 / span 2;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
.lab-add-description { grid-column: 1 / -1; }
.lab-add-poster {
  grid-column: 3;
  grid-row: 1 / span 3;
  align-self: stretch;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.lab-add-poster-picker {
  position: relative;
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 76px;
  padding: 0 10px;
  border: 1px dashed #a6c9b2;
  border-radius: 9px;
  background: #f6faf7;
  color: #286748;
  font-size: 13px;
  font-weight: 650;
}
.lab-add-poster-picker input {
  position: absolute;
  inset: 0;
  z-index: 1;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}
.lab-add-poster-preview {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  border-radius: 8px;
  object-fit: contain;
  pointer-events: none;
}
.lab-add-poster-picker .el-icon { flex: none; }
.lab-add-poster-picker:not(.is-disabled):hover { border-color: #4a926b; }
.lab-add-poster-picker:focus-within { outline: 2px solid #4a926b; outline-offset: 2px; }
.lab-add-poster-picker.is-disabled input { cursor: not-allowed; }
.lab-add-poster-error { margin: 6px 0 0; color: #a13731; font-size: 12px; }
.lab-add-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid #e5eee7;
}
.lab-add-footer :deep(.el-button + .el-button) { margin-left: 0; }
@media (max-width: 640px) {
  .lab-add-form { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 12px; }
  .lab-add-poster { grid-column: 1 / -1; grid-row: 1; }
  .lab-add-time-row { grid-column: 1 / -1; gap: 12px; }
}
@media (max-width: 390px) {
  .lab-add-form { grid-template-columns: minmax(0, 1fr); }
}
</style>
