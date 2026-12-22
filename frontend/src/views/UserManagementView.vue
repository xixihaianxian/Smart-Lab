<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AvatarEditor from '@/components/AvatarEditor.vue'
import { ArrowLeft } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { clearLogin, email as currentAccountEmail, updateProfile } from '@/auth/session'
import searchIconUrl from '@/assets/icons/search.svg'
import previousPageIconUrl from '@/assets/icons/page-previous.svg'
import nextPageIconUrl from '@/assets/icons/page-next.svg'
import adminRoleIconUrl from '@/assets/icons/role.svg'
import studentRoleIconUrl from '@/assets/icons/role-student.svg'
import defaultRoleIconUrl from '@/assets/icons/username.svg'
import addUserIconUrl from '@/assets/icons/user-add.svg'
import emailIconUrl from '@/assets/icons/email.svg'
import phoneIconUrl from '@/assets/icons/phone.svg'
import updateUserIconUrl from '@/assets/icons/user-edit.svg'
import passwordIconUrl from '@/assets/icons/password-lock.svg'
import deleteUsersIconUrl from '@/assets/icons/delete-users.svg'
import deleteFastIconUrl from '@/assets/icons/delete-fast.svg'
import deleteOrdinaryIconUrl from '@/assets/icons/delete-ordinary.svg'

const router = useRouter()
const users = ref([])
const loading = ref(true)
const error = ref('')
const searchName = ref('')
const appliedName = ref('')
const currentPage = ref(1)
const hasLoaded = ref(false)
const pageTransition = ref('management-static')
const pageSize = 10
let pendingRequest
let pendingAddUserRequest
let pendingDeleteRequest
let pendingUserDetailsRequest
let pendingUpdateUserRequest
let originalUpdateUser
const updateUserOpen = ref(false)
const updateUserLoading = ref(false)
const updateUserError = ref('')
const updateUserForm = ref(null)
const updateUserSaving = ref(false)
const updateUserAvatarFile = ref(null)
const updateUserAvatarInitial = computed(() => updateUserForm.value?.username?.trim().charAt(0).toLocaleUpperCase() || '访')
const addUserOpen = ref(false)
const addUserSaving = ref(false)
const deleteMode = ref(false)
const selectedEmails = ref(new Set())
const deletablePageUsers = computed(() => users.value.filter(canDeleteUser))
const selectedOnPage = computed(() => deletablePageUsers.value.filter(({ email }) => selectedEmails.value.has(email)).length)
const deletingUsers = ref(false)
const deleteOptionsOpen = ref(false)
const deleteMethod = ref('')
const addUserFormRef = ref()
const addUserFields = { username: ref(), email: ref(), password: ref() }
const { username: addUsernameInput, email: addEmailInput, password: addPasswordInput } = addUserFields
let lastAccountField = 'username'
const emptyAddUserForm = () => ({ username: '', email: '', password: '' })
const addUserForm = ref(emptyAddUserForm())
const addUserRules = {
  username: [{ required: true, whitespace: true, message: '请输入用户名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' },
  ],
  password: [{ required: true, message: '请输入初始密码', trigger: 'blur' }],
}

const roleIcons = new Map([
  ['admin', adminRoleIconUrl],
  ['student', studentRoleIconUrl],
])

async function handleManagementAccess(response, result) {
  if (response.status === 403 || (response.status === 401 && result?.detail === 'user role not accepted')) {
    ElMessage.warning('只有管理员可以管理用户。')
    await router.replace({ name: 'home' })
    return false
  }
  if (response.status === 401) {
    clearLogin()
    ElMessage.warning('登录已失效，请重新登录。')
    await router.replace({ name: 'login' })
    return false
  }
  return true
}

function resetUpdateUser() {
  pendingUserDetailsRequest?.abort()
  pendingUserDetailsRequest = undefined
  updateUserLoading.value = false
  updateUserError.value = ''
  updateUserForm.value = null
  originalUpdateUser = undefined
  updateUserAvatarFile.value = null
}

async function openUpdateUser(row) {
  if (!row.email || loading.value || deleteMode.value || deletingUsers.value || updateUserOpen.value) return

  resetUpdateUser()
  const request = new AbortController()
  pendingUserDetailsRequest = request
  updateUserOpen.value = true
  updateUserLoading.value = true

  try {
    const params = new URLSearchParams({ email: row.email })
    const response = await fetch(`/api/auth/fetch/all/data?${params}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      signal: request.signal,
    })
    const result = await response.json().catch(() => null)
    if (request.signal.aborted || !(await handleManagementAccess(response, result)) || request.signal.aborted) return
    if (response.status === 404) {
      updateUserError.value = '该用户已不存在，请刷新列表后重试。'
      return
    }
    const details = result?.data
    if (!response.ok || result?.status !== 200 || typeof details?.email !== 'string') {
      throw new Error('User details request failed')
    }

    updateUserForm.value = {
      username: details.userName ?? '',
      email: details.email,
      phone: details.phone ?? '',
      role: details.role ?? '',
      status: details.status == null ? '' : String(details.status),
      avatar: details.avatar || '',
      password: '',
    }
    originalUpdateUser = { ...updateUserForm.value }
  } catch {
    if (!request.signal.aborted) updateUserError.value = '无法加载用户资料，请关闭窗口后重试。'
  } finally {
    if (pendingUserDetailsRequest === request) {
      pendingUserDetailsRequest = undefined
      updateUserLoading.value = false
    }
  }
}

async function submitUpdateUser() {
  if (!updateUserForm.value || !originalUpdateUser || updateUserLoading.value || updateUserSaving.value) return

  const original = originalUpdateUser
  // The API uses email to identify the target account, not as an editable field.
  const body = { email: original.email }
  for (const [field, key] of Object.entries({ username: 'userName', phone: 'phone', role: 'role', status: 'status' })) {
    const value = (updateUserForm.value[field] ?? '').trim()
    if (value && value !== original[field].trim()) body[key] = value
  }
  const password = updateUserForm.value.password
  if (password.trim()) body.passWord = password

  const avatarFile = updateUserAvatarFile.value
  if (!avatarFile && Object.keys(body).length === 1) {
    ElMessage.info('没有需要提交的修改。')
    return
  }

  updateUserSaving.value = true
  const request = new AbortController()
  pendingUpdateUserRequest = request
  const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` }
  let uploading = Boolean(avatarFile)
  let avatarPath

  try {
    if (avatarFile) {
      const uploadBody = new FormData()
      uploadBody.append('file', avatarFile)
      const params = new URLSearchParams({ email: original.email })
      const uploadResponse = await fetch(`/api/upload/avatar?${params}`, {
        method: 'PUT', headers, body: uploadBody, signal: request.signal,
      })
      const uploadResult = await uploadResponse.json().catch(() => null)
      if (request.signal.aborted || !(await handleManagementAccess(uploadResponse, uploadResult)) || request.signal.aborted) return
      avatarPath = uploadResult?.data?.filePath
      if (!uploadResponse.ok || uploadResult?.status !== 200 || typeof avatarPath !== 'string' || !avatarPath) {
        throw new Error('Avatar upload failed')
      }
      // The upload response emits data.filePath; revise reads avatar.file_path.
      body.avatar = { ...uploadResult, file_path: avatarPath }
      uploading = false
    }

    const response = await fetch('/api/auth/user/revise', {
      method: 'PUT',
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: request.signal,
    })
    const result = await response.json().catch(() => null)
    if (request.signal.aborted || !(await handleManagementAccess(response, result)) || request.signal.aborted) return
    if (!response.ok || result?.status !== 200) throw new Error('User update failed')

    if (body.email === currentAccountEmail.value) {
      updateProfile({
        userName: body.userName ?? original.username,
        email: original.email,
        phone: body.phone ?? original.phone,
        avatar: avatarPath ?? original.avatar,
      })
    }
    updateUserOpen.value = false
    ElMessage.success('用户信息已更新。')
    await loadUsers(currentPage.value, appliedName.value)
  } catch {
    if (!request.signal.aborted) {
      ElMessage.error(uploading ? '头像上传失败，未提交用户信息。' : '无法确认修改已保存，请检查后重试。')
    }
  } finally {
    if (pendingUpdateUserRequest === request) {
      pendingUpdateUserRequest = undefined
      updateUserSaving.value = false
    }
  }
}

function focusAddUsername() {
  addUsernameInput.value?.focus()
}

function navigateAddUserFields(event, field) {
  if (addUserSaving.value || event.defaultPrevented || event.isComposing || event.keyCode === 229 ||
    event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return

  const stacked = window.matchMedia('(max-width: 520px)').matches
  const neighbors = stacked
    ? {
        username: { ArrowDown: 'email' },
        email: { ArrowUp: 'username', ArrowDown: 'password' },
        password: { ArrowUp: 'email' },
      }
    : {
        username: { ArrowRight: 'email', ArrowDown: 'password' },
        email: { ArrowLeft: 'username', ArrowDown: 'password' },
        password: { ArrowUp: lastAccountField },
      }
  const target = addUserFields[neighbors[field][event.key]]?.value
  if (!target?.focus) return

  event.preventDefault()
  target.focus()
}

function resetAddUserForm() {
  addUserForm.value = emptyAddUserForm()
  lastAccountField = 'username'
}

async function submitAddUser() {
  if (addUserSaving.value || !addUserFormRef.value) return
  addUserSaving.value = true
  const request = new AbortController()
  pendingAddUserRequest = request

  try {
    const valid = await addUserFormRef.value.validate().catch(() => false)
    if (!valid || request.signal.aborted) return

    const { username, email, password } = addUserForm.value
    const response = await fetch('/api/auth/user/add', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${localStorage.getItem('token')}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ userName: username.trim(), email: email.trim(), passWord: password }),
      signal: request.signal,
    })
    const result = await response.json().catch(() => null)
    if (request.signal.aborted || !(await handleManagementAccess(response, result))) return

    if (!response.ok || result?.status !== 201) {
      ElMessage.error(result?.detail === 'email already exists' ? '该邮箱已被使用。' : '添加用户失败，请检查输入后重试。')
      return
    }

    addUserOpen.value = false
    resetAddUserForm()
    ElMessage.success('用户已添加。')
    await loadUsers(currentPage.value, appliedName.value)
  } catch {
    if (!request.signal.aborted) ElMessage.error('无法提交添加请求，请检查网络后重试。')
  } finally {
    pendingAddUserRequest = undefined
    addUserSaving.value = false
  }
}

async function loadUsers(page, name, { paging = false } = {}) {
  if (pendingRequest || page < 1) return

  const request = new AbortController()
  pendingRequest = request
  loading.value = true
  error.value = ''

  try {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
    if (name) params.set('name', name)
    const response = await fetch(`/api/auth/user/manage?${params}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      signal: request.signal,
    })
    const result = await response.json().catch(() => null)
    if (request.signal.aborted || !(await handleManagementAccess(response, result))) return
    if (!response.ok || result?.status !== 200 || !Array.isArray(result?.data?.users)) {
      throw new Error('User list request failed')
    }
    if (paging && (result.data.total === 0 || result.data.users.length === 0)) {
      ElMessage.warning(page > currentPage.value ? '没有更多数据了。' : '上一页没有数据。')
      return
    }

    pageTransition.value = paging
      ? (page > currentPage.value ? 'management-slide-next' : 'management-slide-previous')
      : 'management-static'
    users.value = result.data.users
    currentPage.value = page
    appliedName.value = name
    hasLoaded.value = true
  } catch {
    if (request.signal.aborted) return
    if (paging) ElMessage.error('无法加载该页，请稍后重试。')
    else error.value = '无法加载用户列表，请稍后重试。'
  } finally {
    if (pendingRequest === request) {
      pendingRequest = undefined
      loading.value = false
    }
  }
}

function canDeleteUser(row) {
  return Boolean(row.email) && row.email !== currentAccountEmail.value
}

function setDeleteSelection(rows, checked) {
  if (!deleteMode.value || loading.value || deletingUsers.value) return
  for (const { email } of rows.filter(canDeleteUser)) {
    if (checked) selectedEmails.value.add(email)
    else selectedEmails.value.delete(email)
  }
}

function startDeleteUsers() {
  if (loading.value || deletingUsers.value || error.value || !deletablePageUsers.value.length) return
  selectedEmails.value.clear()
  deleteMode.value = true
}

function cancelDeleteUsers() {
  deleteOptionsOpen.value = false
  deleteMode.value = false
  selectedEmails.value.clear()
}

function openDeleteOptions() {
  if (!deleteMode.value || loading.value || deletingUsers.value || !selectedEmails.value.size) return
  deleteMethod.value = ''
  deleteOptionsOpen.value = true
}

async function submitDeleteUsers() {
  if (!deleteMode.value || !deleteOptionsOpen.value || deletingUsers.value || loading.value) return
  const mode = deleteMethod.value
  if (mode !== 'fast' && mode !== 'ordinary') return

  const emails = [...selectedEmails.value]
    .filter((email) => canDeleteUser({ email }))
    .map((email) => ({ email }))
  if (!emails.length) return

  deletingUsers.value = true
  const request = new AbortController()
  pendingDeleteRequest = request
  try {
    const response = await fetch('/api/auth/user/delete', {
      method: 'POST',
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ emails, total: emails.length, model: mode }),
      signal: request.signal,
    })
    const result = await response.json().catch(() => null)
    if (request.signal.aborted || !(await handleManagementAccess(response, result))) return
    if (!response.ok || result?.status !== 200) {
      ElMessage.error(result?.detail === 'no data' ? '没有可删除的数据。' : '删除用户失败，请稍后重试。')
      return
    }

    const deletedCount = result.data?.rowcount
    cancelDeleteUsers()
    if (Number.isInteger(deletedCount) && deletedCount >= 0) {
      ElMessage.success(`已删除 ${deletedCount} 条用户数据。`)
    } else {
      ElMessage.warning('删除请求已完成，但接口未返回有效的删除条数。')
    }
    await loadUsers(currentPage.value, appliedName.value)
    while (!request.signal.aborted && !error.value && users.value.length === 0 && currentPage.value > 1) {
      const page = currentPage.value
      await loadUsers(page - 1, appliedName.value)
      if (currentPage.value === page) break
    }
  } catch {
    if (!request.signal.aborted) ElMessage.error('无法确认删除结果，请刷新列表后重试。')
  } finally {
    pendingDeleteRequest = undefined
    deletingUsers.value = false
  }
}

function searchUsers() {
  if (deleteMode.value || deletingUsers.value) return
  return loadUsers(1, searchName.value.trim())
}

function turnPage(step) {
  if (deleteOptionsOpen.value || deletingUsers.value) return
  return loadUsers(currentPage.value + step, appliedName.value, { paging: true })
}

onMounted(searchUsers)
onBeforeUnmount(() => {
  pendingRequest?.abort()
  pendingAddUserRequest?.abort()
  pendingDeleteRequest?.abort()
  pendingUpdateUserRequest?.abort()
  resetUpdateUser()
})
</script>

<template>
  <main class="management-page">
    <header class="management-header">
      <router-link class="management-back" :to="{ name: 'home' }">
        <el-icon aria-hidden="true"><ArrowLeft /></el-icon>
        返回工作台
      </router-link>
      <form class="management-search" role="search" aria-label="搜索用户" @submit.prevent="searchUsers">
        <el-input v-model="searchName" :disabled="deleteMode || deletingUsers" aria-label="用户姓名" placeholder="输入姓名搜索" size="large" clearable>
          <template #prefix><img class="management-search-icon" :src="searchIconUrl" alt="" /></template>
        </el-input>
        <el-button type="primary" native-type="submit" size="large" :loading="loading" :disabled="deleteMode || deletingUsers">搜索</el-button>
      </form>
    </header>

    <section class="management-directory" aria-labelledby="management-list-title" :aria-busy="loading">
      <div class="management-directory-heading">
        <div class="management-list-title-wrap">
          <h1 id="management-list-title">用户列表</h1>
          <span v-if="deleteMode" class="management-selection-count" role="status">已选择 {{ selectedEmails.size }} 人</span>
        </div>
        <div class="management-directory-actions">
          <template v-if="deleteMode">
            <el-button :disabled="deletingUsers" @click="cancelDeleteUsers">取消</el-button>
            <el-button type="danger" :disabled="loading || deletingUsers || selectedEmails.size === 0" @click="openDeleteOptions">
              提交
            </el-button>
          </template>
          <template v-else>
            <el-button type="danger" plain :disabled="loading || deletingUsers || !!error || !deletablePageUsers.length" @click="startDeleteUsers">
              <img class="management-add-icon" :src="deleteUsersIconUrl" alt="" />
              删除用户
            </el-button>
            <el-button type="primary" :disabled="loading || deletingUsers" @click="addUserOpen = true">
              <img class="management-add-icon" :src="addUserIconUrl" alt="" />
              添加用户
            </el-button>
          </template>
        </div>
      </div>
      <p v-if="loading && !hasLoaded" class="management-state" role="status">正在加载用户列表…</p>
      <div v-else-if="error" class="management-state">
        <el-alert :title="error" type="error" show-icon :closable="false" />
      </div>
      <template v-else-if="hasLoaded">
        <div class="management-table-stage">
          <Transition :name="pageTransition">
            <div :key="currentPage" class="management-table-page">
              <el-table :key="deleteMode" :data="users" row-key="email" empty-text="暂无用户" stripe aria-label="用户列表">
                <el-table-column v-if="deleteMode" width="52" align="center">
                  <template #header>
                    <el-checkbox aria-label="全选当前页可删除用户"
                      :model-value="deletablePageUsers.length > 0 && selectedOnPage === deletablePageUsers.length"
                      :indeterminate="selectedOnPage > 0 && selectedOnPage < deletablePageUsers.length"
                      :disabled="loading || deletingUsers || !deletablePageUsers.length"
                      @change="setDeleteSelection(deletablePageUsers, $event)" />
                  </template>
                  <template #default="{ row }">
                    <el-checkbox :aria-label="`选择用户 ${row.userName || row.email}`"
                      :model-value="selectedEmails.has(row.email)"
                      :disabled="loading || deletingUsers || !canDeleteUser(row)"
                      @change="setDeleteSelection([row], $event)" />
                  </template>
                </el-table-column>
                <el-table-column prop="userName" label="用户名" min-width="150" show-overflow-tooltip />
                <el-table-column prop="email" label="邮箱" min-width="220" show-overflow-tooltip />
                <el-table-column label="手机号" min-width="145">
                  <template #default="{ row }">{{ row.phone || '—' }}</template>
                </el-table-column>
                <el-table-column prop="role" label="角色" min-width="120">
                  <template #default="{ row }">
                    <span class="management-role">
                      <img :src="roleIcons.get(row.role) ?? defaultRoleIconUrl" alt="" width="18" height="18" />
                      <span>{{ row.role || '—' }}</span>
                    </span>
                  </template>
                </el-table-column>
                <el-table-column label="状态" min-width="100">
                  <template #default="{ row }">
                    <span v-if="row.status === '1' || row.status === '0'" class="management-status" :class="{ 'is-active': row.status === '1' }">
                      {{ row.status === '1' ? '激活' : '禁用' }}
                    </span>
                    <span v-else>{{ row.status }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="112" align="center">
                  <template #default="{ row }">
                    <button class="management-update-trigger" type="button" :aria-label="`更新用户 ${row.userName || row.email}`"
                      :disabled="loading || deleteMode || deletingUsers || updateUserOpen || !row.email"
                      @click="openUpdateUser(row)">
                      <img :src="updateUserIconUrl" alt="" width="16" height="16" />
                      <span>更新</span>
                    </button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </Transition>
        </div>
        <nav class="management-pagination" aria-label="用户列表分页">
          <button class="management-page-button" type="button" aria-label="上一页" :disabled="loading || deletingUsers || currentPage === 1" @click="turnPage(-1)">
            <img :src="previousPageIconUrl" alt="" />
          </button>
          <div v-if="currentPage > 1" class="management-page-number">
            <span>上一页</span><strong>{{ currentPage - 1 }}</strong>
          </div>
          <div class="management-page-number is-current" aria-current="page">
            <span>当前页</span><strong>{{ currentPage }}</strong>
          </div>
          <div class="management-page-number">
            <span>下一页</span><strong>{{ currentPage + 1 }}</strong>
          </div>
          <button class="management-page-button" type="button" aria-label="下一页" :disabled="loading || deletingUsers" @click="turnPage(1)">
            <img :src="nextPageIconUrl" alt="" />
          </button>
        </nav>
      </template>
    </section>

    <el-dialog v-model="updateUserOpen" class="management-update-dialog" width="min(1100px, 96vw)"
      append-to-body align-center destroy-on-close :close-on-click-modal="false"
      :show-close="!updateUserSaving" :close-on-press-escape="!updateUserSaving" @close="resetUpdateUser">
      <template #header="{ titleId }">
        <div class="management-update-heading">
          <span class="management-update-mark"><img :src="updateUserIconUrl" alt="" width="22" height="22" /></span>
          <h2 :id="titleId">更新用户</h2>
        </div>
      </template>

      <div v-if="updateUserLoading" class="management-update-loading" role="status">
        <p>正在加载用户资料…</p>
        <el-skeleton :rows="3" animated aria-hidden="true" />
      </div>
      <el-alert v-else-if="updateUserError" :title="updateUserError" type="error" show-icon :closable="false" />
      <template v-else-if="updateUserForm">
        <div class="management-update-layout">
          <el-form id="management-update-form" :model="updateUserForm" :disabled="updateUserSaving"
            class="management-update-form" label-position="top" size="large" @submit.prevent="submitUpdateUser">
            <div class="management-update-fields">
              <section aria-labelledby="management-update-profile">
                <h3 id="management-update-profile">基本资料</h3>
                <el-form-item label="用户名">
                  <el-input v-model="updateUserForm.username">
                    <template #prefix><img class="management-update-field-icon" :src="defaultRoleIconUrl" alt="" /></template>
                  </el-input>
                </el-form-item>
                <el-form-item label="手机号">
                  <el-input v-model="updateUserForm.phone" type="tel" placeholder="未填写">
                    <template #prefix><img class="management-update-field-icon" :src="phoneIconUrl" alt="" /></template>
                  </el-input>
                </el-form-item>
                <el-form-item class="management-update-field-wide" label="邮箱（不可修改）">
                  <el-input :model-value="updateUserForm.email" type="email" readonly>
                    <template #prefix><img class="management-update-field-icon" :src="emailIconUrl" alt="" /></template>
                  </el-input>
                </el-form-item>
              </section>
              <section class="management-update-settings" aria-labelledby="management-update-settings">
                <h3 id="management-update-settings">账号设置</h3>
                <el-form-item label="角色">
                  <el-input v-model="updateUserForm.role">
                    <template #prefix><img class="management-update-field-icon" :src="roleIcons.get(updateUserForm.role) ?? defaultRoleIconUrl" alt="" /></template>
                  </el-input>
                </el-form-item>
                <el-form-item label="状态">
                  <el-select v-model="updateUserForm.status" class="management-status-select" placeholder="请选择状态"
                    clearable popper-class="management-status-select-popper">
                    <el-option label="激活" value="1" />
                    <el-option label="禁用" value="0" />
                  </el-select>
                </el-form-item>
                <el-form-item class="management-update-field-wide" label="新密码">
                  <el-input v-model="updateUserForm.password" type="password" autocomplete="new-password"
                    placeholder="留空则不修改密码" show-password>
                    <template #prefix><img class="management-update-field-icon" :src="passwordIconUrl" alt="" /></template>
                  </el-input>
                </el-form-item>
              </section>
            </div>
          </el-form>
          <aside class="management-update-identity" aria-label="用户头像">
            <AvatarEditor v-slot="{ previewUrl }" v-model="updateUserAvatarFile" :active="updateUserOpen"
              :disabled="updateUserSaving">
              <el-avatar shape="circle" :src="previewUrl || updateUserForm.avatar || undefined" alt="">
                <span class="management-update-avatar-initial">{{ updateUserAvatarInitial }}</span>
              </el-avatar>
            </AvatarEditor>
            <button v-if="updateUserAvatarFile" class="management-update-avatar-reset" type="button"
              :disabled="updateUserSaving" @click="updateUserAvatarFile = null">撤销</button>
          </aside>
        </div>
      </template>
      <template #footer>
        <div class="management-update-footer">
          <p v-if="updateUserForm">留空不修改。</p>
          <div class="management-update-actions">
            <el-button :disabled="updateUserSaving" @click="updateUserOpen = false">取消</el-button>
            <el-button type="primary" native-type="submit" form="management-update-form"
              :disabled="!updateUserForm" :loading="updateUserSaving">提交</el-button>
          </div>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="deleteOptionsOpen" class="management-delete-dialog"
      width="min(560px, 92vw)" append-to-body align-center :close-on-click-modal="false"
      :show-close="!deletingUsers" :close-on-press-escape="!deletingUsers">
      <template #header="{ titleId }">
        <div class="management-delete-heading">
          <span class="management-delete-mark"><img :src="deleteUsersIconUrl" alt="" width="22" height="22" /></span>
          <h2 :id="titleId">选择删除方式</h2>
        </div>
      </template>
      <p class="management-delete-note">即将删除 <strong>{{ selectedEmails.size }}</strong> 个用户，删除后无法恢复。</p>
      <el-radio-group v-model="deleteMethod" aria-label="删除方式" :disabled="deletingUsers" class="management-delete-methods">
        <el-radio value="fast" border>
          <span class="management-delete-option">
            <img :src="deleteFastIconUrl" alt="" width="20" height="20" />
            <strong>快速</strong>
            <span>批量删除选中的用户</span>
          </span>
        </el-radio>
        <el-radio value="ordinary" border>
          <span class="management-delete-option">
            <img :src="deleteOrdinaryIconUrl" alt="" width="20" height="20" />
            <strong>普通</strong>
            <span>逐个删除选中的用户</span>
          </span>
        </el-radio>
      </el-radio-group>
      <template #footer>
        <div class="management-delete-actions">
          <el-button :disabled="deletingUsers" @click="deleteOptionsOpen = false">取消</el-button>
          <el-button type="danger" :disabled="!deleteMethod" :loading="deletingUsers" @click="submitDeleteUsers">确认删除</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="addUserOpen" class="management-add-dialog" width="min(640px, 92vw)"
      append-to-body align-center destroy-on-close :close-on-click-modal="false"
      :show-close="!addUserSaving" :close-on-press-escape="!addUserSaving" @opened="focusAddUsername" @close="resetAddUserForm">
      <template #header="{ titleId }">
        <div class="management-add-heading">
          <span class="management-add-mark"><img :src="addUserIconUrl" alt="" width="22" height="22" /></span>
          <h2 :id="titleId">添加用户</h2>
        </div>
      </template>
      <el-form ref="addUserFormRef" class="management-add-form" :model="addUserForm" :rules="addUserRules" label-position="top"
        :disabled="addUserSaving" @submit.prevent="submitAddUser">
        <div class="management-add-fields">
          <el-form-item label="用户名" prop="username">
            <el-input ref="addUsernameInput" v-model="addUserForm.username" size="large" autocomplete="off"
              placeholder="请输入用户名" @focus="lastAccountField = 'username'" @keydown="navigateAddUserFields($event, 'username')">
              <template #prefix><img class="management-add-field-icon" :src="defaultRoleIconUrl" alt="" /></template>
            </el-input>
          </el-form-item>
          <el-form-item label="邮箱" prop="email">
            <el-input ref="addEmailInput" v-model.trim="addUserForm.email" size="large" type="email" autocomplete="off"
              placeholder="请输入邮箱" @focus="lastAccountField = 'email'" @keydown="navigateAddUserFields($event, 'email')">
              <template #prefix><img class="management-add-field-icon" :src="emailIconUrl" alt="" /></template>
            </el-input>
          </el-form-item>
          <el-form-item class="management-add-password" label="初始密码" prop="password">
            <el-input ref="addPasswordInput" v-model="addUserForm.password" size="large" type="password" autocomplete="new-password"
              placeholder="请设置初始密码" show-password @keydown="navigateAddUserFields($event, 'password')">
              <template #prefix><img class="management-add-field-icon" :src="passwordIconUrl" alt="" /></template>
            </el-input>
          </el-form-item>
        </div>
        <div class="management-add-footer">
          <p class="management-add-role">
            <img :src="studentRoleIconUrl" alt="" width="18" height="18" />
            <span>默认角色：<strong>学生</strong></span>
          </p>
          <div class="management-add-actions">
            <el-button @click="addUserOpen = false">取消</el-button>
            <el-button type="primary" native-type="submit" :loading="addUserSaving">添加用户</el-button>
          </div>
        </div>
      </el-form>
    </el-dialog>
  </main>
</template>

<style scoped>
.management-page {
  --management-gutter: clamp(16px, 4vw, 56px);
  min-height: 100vh;
  min-height: 100dvh;
  padding-bottom: 40px;
  background: #f8faf8;
  color: #263e32;
}
.management-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 24px;
  padding: 20px var(--management-gutter);
  border-bottom: 1px solid #e5eee7;
  background: #fff;
}
.management-back {
  display: inline-flex;
  min-height: 32px;
  align-items: center;
  gap: 8px;
  color: #28754e;
  font-size: 13px;
  text-decoration: none;
}
.management-back:hover { text-decoration: underline; }
.management-page,
:global(.management-add-dialog),
:global(.management-delete-dialog),
:global(.management-update-dialog) {
  --el-color-primary: #28754e;
  --el-color-primary-light-3: #398c60;
  --el-color-primary-light-5: #79ae8e;
  --el-color-primary-light-7: #b8d9c2;
  --el-color-primary-light-9: #eaf5ee;
  --el-color-primary-dark-2: #1e5d3d;
}
.management-search {
  display: flex;
  width: min(100%, 340px);
  margin-inline-start: auto;
  align-items: center;
  gap: 8px;
}
.management-search :deep(.el-input) { min-width: 0; }
.management-search :deep(.el-button) { flex: none; }
.management-search-icon { display: block; width: 18px; height: 18px; }
@media (max-width: 600px) {
  .management-search { width: 100%; margin-inline-start: 0; }
}
.management-directory {
  margin: 24px var(--management-gutter) 0;
  overflow: hidden;
  border: 1px solid #dcebe0;
  border-radius: 14px;
  background: #fff;
}
.management-directory-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 20px clamp(16px, 3vw, 28px);
}
.management-list-title-wrap { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.management-selection-count { padding: 4px 9px; border-radius: 999px; background: #eef7ef; color: #28754e; font-size: 12px; font-weight: 600; }
.management-directory-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
.management-directory-actions :deep(.el-button + .el-button) { margin-inline-start: 0; }
:global(.management-delete-dialog.el-dialog) {
  --el-dialog-padding-primary: clamp(16px, 4vw, 26px);
  --el-dialog-border-radius: 16px;
  max-height: 92vh;
  max-height: 92dvh;
  overflow-y: auto;
  overscroll-behavior-y: contain;
}
.management-delete-heading { display: flex; align-items: center; gap: 12px; }
.management-delete-heading h2 { margin: 0; color: #263e32; font-size: 20px; line-height: 1.4; }
.management-delete-mark {
  display: grid;
  width: 40px;
  height: 40px;
  flex: 0 0 40px;
  place-items: center;
  border-radius: 10px;
  background: #fbefed;
}
.management-delete-note {
  margin: 0 0 14px;
  padding: 10px 12px;
  border: 1px solid #f0e1d8;
  border-radius: 8px;
  background: #fcf6f1;
  color: #734c3a;
  font-size: 13px;
  line-height: 1.6;
}
.management-delete-methods { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; width: 100%; }
.management-delete-methods :deep(.el-radio.is-bordered) {
  align-items: flex-start;
  height: auto;
  min-width: 0;
  margin: 0;
  padding: 14px;
  border-color: #dcebe0;
  border-radius: 10px;
  white-space: normal;
}
.management-delete-methods :deep(.el-radio:not(.is-disabled):hover) { border-color: #79ae8e; }
.management-delete-methods :deep(.el-radio.is-bordered.is-checked) { border-color: #28754e; background: #eef7ef; }
.management-delete-methods :deep(.el-radio:has(input:focus-visible)) { outline: 2px solid #28754e; outline-offset: 2px; }
.management-delete-option { display: grid; gap: 4px; color: #506b5a; font-size: 13px; line-height: 1.5; }
.management-delete-option strong { color: #263e32; font-size: 15px; }
.management-delete-option img { margin-bottom: 3px; }
.management-delete-actions { display: flex; justify-content: flex-end; padding-top: 14px; border-top: 1px solid #e5eee7; }
@media (max-width: 420px) {
  .management-delete-methods { grid-template-columns: minmax(0, 1fr); }
  .management-delete-option { grid-template-columns: 20px 1fr; align-items: center; column-gap: 8px; }
  .management-delete-option img { grid-row: span 2; margin: 0; }
}
.management-update-trigger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 32px;
  padding: 0 10px;
  border: 1px solid #d8eadc;
  border-radius: 8px;
  background: #f0f7f1;
  color: #286343;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color .18s ease, border-color .18s ease;
}
.management-update-trigger:hover:not(:disabled) { border-color: #9ec9ac; background: #e5f2e8; }
.management-update-trigger:disabled { opacity: .55; cursor: not-allowed; }
.management-update-trigger img { display: block; flex: none; }
:global(.management-update-dialog.el-dialog) {
  --el-dialog-padding-primary: 16px;
  --el-dialog-border-radius: 16px;
  max-height: 92vh;
  max-height: 92dvh;
  overflow-y: auto;
  overscroll-behavior-y: contain;
}
.management-update-heading { display: flex; align-items: center; gap: 12px; }
.management-update-heading h2 { margin: 0; color: #263e32; font-size: 21px; line-height: 1.35; }
.management-update-mark {
  display: grid;
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  place-items: center;
  border-radius: 11px;
  background: #e8f4eb;
}
.management-update-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) clamp(180px, 20vw, 220px);
  align-items: center;
  gap: clamp(24px, 3vw, 38px);
}
.management-update-form { min-width: 0; }
.management-update-identity {
  display: grid;
  justify-items: center;
  align-content: center;
  align-self: stretch;
  min-width: 0;
  padding: 4px 0;
}
.management-update-identity { --management-avatar-size: clamp(148px, 15vw, 172px); }
.management-update-identity :deep(.avatar-preview-wrap) { width: var(--management-avatar-size); }
.management-update-identity :deep(.el-avatar) {
  --el-avatar-size: var(--management-avatar-size);
  display: flex;
  border: 1px solid #d8eadc;
  background: #e5f2e8;
}
.management-update-avatar-initial { color: #357c5c; font-size: clamp(38px, 5vw, 50px); font-weight: 700; }
.management-update-avatar-reset {
  padding: 4px 8px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #28754e;
  font-size: 13px;
  cursor: pointer;
}
.management-update-avatar-reset:hover:not(:disabled) { background: #eef7ef; }
.management-update-avatar-reset:disabled { opacity: .6; cursor: not-allowed; }
.management-update-loading p { margin: 0 0 14px; color: #506b5a; }
.management-update-fields section {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  column-gap: 14px;
  min-width: 0;
}
.management-update-fields h3 { grid-column: 1 / -1; margin: 0 0 8px; color: #263e32; font-size: 15px; }
.management-update-field-wide { grid-column: auto; }
.management-update-settings { padding-top: 8px; border-top: 1px solid #e5eee7; }
.management-update-form :deep(.el-form-item) { margin-bottom: 9px; }
.management-update-form :deep(.el-form-item__label) { color: #344d40; font-weight: 600; }
.management-update-form :deep(.el-input__wrapper),
.management-update-form :deep(.el-select__wrapper) { border-radius: 8px; }
.management-status-select {
  --el-border-color: #dcebe0;
  --el-border-color-hover: #8fb89c;
  --el-select-input-color: #506b5a;
  --el-text-color-regular: #344d40;
}
.management-update-field-icon { display: block; width: 16px; height: 16px; }
:global(.management-status-select-popper.el-popper) {
  --el-color-primary: #28754e;
  --el-border-color-light: #dcebe0;
  --el-fill-color-light: #eef7ef;
  --el-text-color-regular: #344d40;
}
:global(.management-status-select-popper .el-select-dropdown__item.is-selected:not(.is-hovering)) {
  background-color: #e5f2e8;
}
.management-update-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
  padding-top: 14px;
  border-top: 1px solid #e5eee7;
  text-align: start;
}
.management-update-footer p { margin: 0; color: #506b5a; font-size: 13px; line-height: 1.5; }
.management-update-actions { display: flex; margin-inline-start: auto; }
@media (max-width: 760px) {
  .management-update-layout { grid-template-columns: minmax(0, 1fr); gap: 14px; }
  .management-update-identity { grid-row: 1; justify-self: end; align-self: start; padding: 0; }
  .management-update-identity { --management-avatar-size: 82px; }
  .management-update-identity :deep(.avatar-edit-button) { min-height: 32px; padding-inline: 8px; }
  .management-update-avatar-initial { font-size: 30px; }
}
@media (max-width: 560px) {
  .management-update-fields section { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 420px) {
  .management-update-fields section { grid-template-columns: minmax(0, 1fr); }
}
.management-add-icon { width: 16px; height: 16px; margin-inline-end: 6px; }
:global(.management-add-dialog.el-dialog) {
  --el-dialog-padding-primary: clamp(16px, 4vw, 28px);
  --el-dialog-border-radius: 16px;
  max-height: 92vh;
  max-height: 92dvh;
  overflow-y: auto;
  overscroll-behavior-y: contain;
}
.management-add-heading {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 16px;
  border-bottom: 1px solid #e5eee7;
}
.management-add-heading h2 { margin: 0; color: #263e32; font-size: 21px; line-height: 1.35; }
.management-add-mark {
  display: grid;
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  place-items: center;
  border-radius: 11px;
  background: #28754e;
}
.management-add-fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 18px; }
.management-add-password { grid-column: 1 / -1; }
.management-add-form :deep(.el-form-item) { min-width: 0; margin-bottom: 22px; }
.management-add-form :deep(.el-form-item__label) { color: #344d40; font-weight: 650; }
.management-add-form :deep(.el-input__wrapper) { --el-input-border-radius: 9px; --el-input-border-color: #dcebe0; --el-input-hover-border-color: #8fb89c; }
.management-add-field-icon { display: block; width: 17px; height: 17px; }
.management-add-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #e5eee7;
}
.management-add-role {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  margin: 0;
  padding: 5px 9px;
  border-radius: 7px;
  background: #eef7ef;
  color: #365b45;
  font-size: 13px;
}
.management-add-actions { display: flex; justify-content: flex-end; margin-inline-start: auto; }
@media (max-width: 520px) {
  .management-add-fields { grid-template-columns: minmax(0, 1fr); }
}
.management-directory-heading h1 { margin: 0; font-size: 18px; font-weight: 700; }
.management-state { margin: 0; color: #506b5a; font-size: 13px; }
.management-state { padding: 6px 18px 18px; }
.management-table-stage { display: grid; overflow: hidden; }
.management-table-page { grid-area: 1 / 1; min-width: 0; }
.management-slide-next-enter-active, .management-slide-next-leave-active,
.management-slide-previous-enter-active, .management-slide-previous-leave-active {
  transition: transform .24s ease, opacity .24s ease;
  pointer-events: none;
}
.management-slide-next-enter-from, .management-slide-previous-leave-to { transform: translateX(36px); opacity: 0; }
.management-slide-next-leave-to, .management-slide-previous-enter-from { transform: translateX(-36px); opacity: 0; }
@media (prefers-reduced-motion: reduce) {
  .management-slide-next-enter-from, .management-slide-next-leave-to,
  .management-slide-previous-enter-from, .management-slide-previous-leave-to { transform: none; }
}
.management-pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: clamp(4px, 2vw, 10px);
  padding: 16px 8px;
  border-top: 1px solid #e5eee7;
  background: #f8faf8;
}
.management-page-button {
  display: grid;
  flex: 0 0 40px;
  height: 40px;
  place-items: center;
  border: 1px solid #dcebe0;
  border-radius: 9px;
  background: #fff;
  cursor: pointer;
}
.management-page-button:not(:disabled):hover { background: #eef7ef; border-color: #8fb89c; }
.management-page-button:disabled { opacity: .55; background: #f4f7f4; cursor: not-allowed; }
.management-page-button img { display: block; width: 18px; height: 18px; }
.management-page-number {
  display: grid;
  gap: 3px;
  min-width: 48px;
  padding: 5px 4px;
  border-radius: 8px;
  color: #506b5a;
  text-align: center;
  font-size: 12px;
}
.management-page-number strong { font-size: 14px; font-variant-numeric: tabular-nums; }
.management-page-number.is-current { color: #215f40; background: #e5f2e8; }
.management-role { display: inline-flex; align-items: center; gap: 7px; color: #344d40; }
.management-role img { display: block; flex: none; }
.management-status {
  display: inline-flex;
  padding: 2px 9px;
  border-radius: 999px;
  background: #f0f3f0;
  color: #56645b;
  font-size: 12px;
  line-height: 1.6;
}
.management-status.is-active { background: #e5f2e8; color: #215f40; }
.management-directory :deep(.el-table__cell) { padding-block: 12px; }
.management-directory :deep(.el-table) {
  --el-table-header-bg-color: #eef7ef;
  --el-table-header-text-color: #304738;
  --el-table-border-color: #e5eee7;
}
</style>
