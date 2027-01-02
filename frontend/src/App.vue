<script setup>
import { computed, ref, watch } from 'vue'
import AvatarEditor from '@/components/AvatarEditor.vue'
import logoUrl from '@/assets/icons/logo.svg'
import roleIconUrl from '@/assets/icons/role.svg'
import usernameIconUrl from '@/assets/icons/username.svg'
import emailIconUrl from '@/assets/icons/email.svg'
import phoneIconUrl from '@/assets/icons/phone.svg'
import privacyShieldUrl from '@/assets/icons/privacy-shield.svg'
import passwordLockUrl from '@/assets/icons/password-lock.svg'
import passwordKeyUrl from '@/assets/icons/password-key.svg'
import { avatar, username, email, phone, updateProfile, clearLogin } from '@/auth/session'
import { ElMessage } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowRight,
  Calendar,
  ChatLineRound,
  Grid,
  House,
  Lock,
  Management,
  Menu as MenuIcon,
  Moon,
  Sunny,
  User,
  Setting,
  SwitchButton,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const mobileMenuOpen = ref(false)
const accountMenuOpen = ref(false)
const profileOpen = ref(false)
const profileLoading = ref(false)
const profileSaving = ref(false)
const profileRole = ref('')
const avatarFile = ref(null)
const privacyOpen = ref(false)
const passwordSaving = ref(false)
const passwordErrors = new Map([
  ['verify password failed', '旧密码不正确。'],
  ['old password not equal new password', '新密码不能与旧密码相同。'],
  ['confirm password not equal new password', '两次输入的新密码不一致。'],
])
const passwordForm = ref({ oldPassword: '', newPassword: '', confirm_password: '' })
const settingsOpen = ref(false)
const showDate = ref(localStorage.getItem('showDate') !== 'false')
const profileForm = ref({ username: '', email: '', phone: '', avatar: '' })
const profileFormRef = ref()
const accountButtonRef = ref()
const sidebarInnerRef = ref(null)
const sidebarNotchStyle = ref(null)

watch(privacyOpen, (open) => {
  if (open) return
  passwordForm.value = { oldPassword: '', newPassword: '', confirm_password: '' }
})

async function submitPasswordChange() {
  if (passwordSaving.value || !privacyOpen.value) return
  passwordSaving.value = true

  try {
    const { oldPassword, newPassword, confirm_password: confirmPassword } = passwordForm.value
    const token = localStorage.getItem('token')
    const response = await fetch('/api/upload/password', {
      method: 'PUT',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ oldPassword, newPassword, confirmPassword }),
    })

    if (response.status === 401) {
      clearLogin()
      privacyOpen.value = false
      await router.replace('/login')
      ElMessage.warning('登录已失效，请重新登录。')
      return
    }

    const result = await response.json().catch(() => null)
    if (!response.ok || result?.status !== 200) {
      const message = response.status === 400 ? passwordErrors.get(result?.detail) : null
      ElMessage.error(message ?? '密码更新失败，请稍后重试。')
      return
    }

    privacyOpen.value = false
    ElMessage.success('密码已更新。')
  } catch {
    ElMessage.error('无法提交密码更新，请检查网络后重试。')
  } finally {
    passwordSaving.value = false
  }
}

watch(profileOpen, (open) => {
  if (!open) avatarFile.value = null
})

const profileRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }, { type: 'email', message: '请输入有效邮箱', trigger: 'blur' }],
}
const avatarInitial = computed(() => username.value.trim().charAt(0).toLocaleUpperCase() || '访')
const profileAvatarInitial = computed(() => profileForm.value.username.trim().charAt(0).toLocaleUpperCase() || '访')
const today = computed(() =>
  new Intl.DateTimeFormat('zh-CN', {
    month: 'long',
    day: 'numeric',
    weekday: 'long',
  }).format(new Date()),
)

const navigation = [
  { path: '/', label: '工作台', icon: House },
  { path: '/labs', label: '实验室预约', icon: Grid },
  { path: '/reservations', label: '我的预约', icon: Calendar },
]

watch(
  () => route.path,
  () => {
    mobileMenuOpen.value = false
    accountMenuOpen.value = false
  },
)

function updateSidebarNotch() {
  const sidebar = sidebarInnerRef.value
  const active = sidebar?.querySelector('.nav-item[aria-current="page"]')
  if (!active) {
    sidebarNotchStyle.value = null
    return
  }

  const row = active.getBoundingClientRect()
  if (!row.height) return
  sidebarNotchStyle.value = {
    '--sidebar-notch-top': `${row.top - sidebar.getBoundingClientRect().top}px`,
    '--sidebar-notch-height': `${row.height}px`,
  }
}

watch(() => route.path, updateSidebarNotch, { flush: 'post' })
watch(sidebarInnerRef, (sidebar, _, onCleanup) => {
  updateSidebarNotch()
  if (!sidebar) return
  const observer = new ResizeObserver(updateSidebarNotch)
  observer.observe(sidebar)
  for (const nav of sidebar.querySelectorAll('.side-nav')) observer.observe(nav)
  onCleanup(() => observer.disconnect())
}, { flush: 'post' })

function navigate(path) {
  mobileMenuOpen.value = false
  router.push(path)
}

function toggleDate(value) {
  showDate.value = value
  localStorage.setItem('showDate', String(value))
}

function closeAccountMenuOnEscape() {
  if (!accountMenuOpen.value) return
  accountButtonRef.value?.focus()
  accountMenuOpen.value = false
}

async function openProfile() {
  accountMenuOpen.value = false
  avatarFile.value = null
  profileRole.value = ''
  profileForm.value = {
    username: username.value,
    email: email.value,
    phone: phone.value,
    avatar: avatar.value || '',
  }
  profileOpen.value = true
  profileLoading.value = true
  try {
    const response = await fetch('/api/auth/user', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
    })
    if (response.status === 401) {
      clearLogin()
      profileOpen.value = false
      await router.replace('/login')
      ElMessage.warning('\u767b\u5f55\u5df2\u5931\u6548\uff0c\u8bf7\u91cd\u65b0\u767b\u5f55')
      return
    }
    const result = await response.json()
    if (!response.ok || result?.status !== 200 || !result?.data) {
      throw new Error('Profile request failed')
    }
    if (!profileOpen.value) return
    profileRole.value = result.data.role == null ? '' : String(result.data.role)
    updateProfile(result.data)
    profileForm.value = {
      username: result.data.userName ?? result.data.username ?? '',
      email: result.data.email ?? '',
      phone: result.data.phone ?? '',
      avatar: result.data.avatar ?? '',
    }
  } catch {
    if (profileOpen.value) ElMessage.warning('\u65e0\u6cd5\u83b7\u53d6\u7528\u6237\u8d44\u6599\uff0c\u5df2\u663e\u793a\u672c\u673a\u7f13\u5b58\u7684\u4fe1\u606f')
  } finally {
    profileLoading.value = false
  }
}

async function saveProfile() {
  if (profileLoading.value || profileSaving.value || !profileFormRef.value) return
  try {
    await profileFormRef.value.validate()
  } catch {
    return
  }

  profileSaving.value = true
  const token = localStorage.getItem('token')
  const selectedAvatar = avatarFile.value
  const profile = {
    userName: profileForm.value.username.trim(),
    email: profileForm.value.email.trim(),
    phone: profileForm.value.phone.trim(),
    avatar: profileForm.value.avatar,
  }
  const body = { update: { userName: profile.userName, phone: profile.phone } }
  if (profile.email !== email.value) body.update.email = profile.email

  try {
    if (selectedAvatar) {
      const uploadBody = new FormData()
      uploadBody.append('file', selectedAvatar)
      const uploadResponse = await fetch('/api/upload/file', {
        method: 'PUT',
        headers: { Authorization: `Bearer ${token}` },
        body: uploadBody,
      })
      if (uploadResponse.status === 401) throw new Error('unauthorized')
      const uploadResult = await uploadResponse.json().catch(() => null)
      const uploadedAvatar = uploadResult?.data
      if (!uploadResponse.ok || uploadResult?.status !== 200 || !uploadedAvatar?.filePath) {
        throw new Error('upload')
      }
      body.avatar = uploadedAvatar
    }

    const response = await fetch('/api/auth/update/user/info', {
      method: 'PUT',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    if (response.status === 401) throw new Error('unauthorized')
    const result = await response.json().catch(() => null)
    if (!response.ok || result?.status !== 200 || (selectedAvatar && !result.data?.avatar)) {
      throw new Error('update')
    }

    updateProfile({ ...profile, avatar: result.data?.avatar ?? profile.avatar })
    profileOpen.value = false
    ElMessage.success('\u4e2a\u4eba\u8d44\u6599\u5df2\u4fdd\u5b58')
  } catch (error) {
    if (error.message === 'unauthorized') {
      clearLogin()
      profileOpen.value = false
      await router.replace('/login')
      ElMessage.warning('\u767b\u5f55\u5df2\u5931\u6548\uff0c\u8bf7\u91cd\u65b0\u767b\u5f55')
    } else {
      ElMessage.error(error.message === 'upload' ? '\u5934\u50cf\u4e0a\u4f20\u5931\u8d25\uff0c\u8bf7\u91cd\u8bd5' : '\u4e2a\u4eba\u8d44\u6599\u4fdd\u5b58\u5931\u8d25\uff0c\u8bf7\u91cd\u8bd5')
    }
  } finally {
    profileSaving.value = false
  }
}

function signOut() {
  accountMenuOpen.value = false
  clearLogin()
  router.replace('/login')
}
</script>

<template>
  <div v-if="route.name === 'login' || route.name === 'register'" class="login-route">
    <router-view />
  </div>
  <router-view v-else-if="route.meta.standalone" />
  <div v-else class="app-shell">
    <header class="topbar">
      <div class="topbar-brand">
        <el-button
          class="mobile-menu-button"
          text
          circle
          aria-label="打开导航菜单"
          @click="mobileMenuOpen = true"
        >
          <el-icon :size="21"><MenuIcon /></el-icon>
        </el-button>
        <router-link to="/" class="brand-link" aria-label="Smart Lab 首页">
          <img class="brand-mark" :src="logoUrl" alt="" width="42" height="42" />
          <span class="brand-name">Smart<span>Lab</span><small>实验室预约平台</small></span>
        </router-link>
      </div>

      <div class="topbar-right">
        <span v-if="showDate" class="topbar-date"><el-icon><Sunny /></el-icon>{{ today }}</span>
        <span v-if="showDate" class="topbar-divider"></span>
        <div class="account-area" @mouseenter="accountMenuOpen = true" @mouseleave="accountMenuOpen = false" @keydown.esc.stop="closeAccountMenuOnEscape" @focusout="(event) => { if (!event.currentTarget.contains(event.relatedTarget)) accountMenuOpen = false }">
          <button ref="accountButtonRef" class="account-link" type="button" aria-haspopup="menu" :aria-expanded="accountMenuOpen" aria-controls="account-menu" @click="accountMenuOpen = true" @keydown.down.prevent="accountMenuOpen = true" @focus="accountMenuOpen = true">
            <span class="user-avatar" aria-hidden="true">
              <img v-if="avatar" :src="avatar" alt="" />
              <template v-else>{{ avatarInitial }}</template>
            </span>
            <span class="user-name">你好，{{ username || '访客' }}</span>
          </button>
          <Transition name="account-menu">
            <div v-if="accountMenuOpen" id="account-menu" class="account-menu" role="menu" aria-label="账户菜单">
              <div class="account-menu-heading">
                <span class="user-avatar" aria-hidden="true"><img v-if="avatar" :src="avatar" alt="" /><template v-else>{{ avatarInitial }}</template></span>
                <span class="account-menu-name">{{ username || '访客' }}</span>
              </div>
              <button type="button" role="menuitem" @click="openProfile"><el-icon><User /></el-icon>简介</button>
              <button type="button" role="menuitem" @click="accountMenuOpen = false; privacyOpen = true"><el-icon aria-hidden="true"><Lock /></el-icon>隐私</button>
              <div class="account-menu-group" role="group" aria-label="设置与管理">
                <button type="button" role="menuitem" @click="accountMenuOpen = false; settingsOpen = true"><el-icon aria-hidden="true"><Setting /></el-icon>设置</button>
                <button type="button" role="menuitem" @click="navigate({ name: 'user-management' })"><el-icon aria-hidden="true"><Management /></el-icon>管理</button>
              </div>
              <button type="button" role="menuitem" class="sign-out" @click="signOut"><el-icon><SwitchButton /></el-icon>退出</button>
            </div>
          </Transition>
        </div>
      </div>
    </header>

    <div class="shell-body">
      <aside class="sidebar" aria-label="侧边导航">
        <div ref="sidebarInnerRef" class="sidebar-inner">
          <span v-if="sidebarNotchStyle" class="sidebar-notch" :style="sidebarNotchStyle" aria-hidden="true"></span>
          <p class="menu-caption">工作空间</p>
          <nav class="side-nav" aria-label="主导航">
            <button
              v-for="item in navigation"
              :key="item.path"
              type="button"
              class="nav-item"
              :class="{ 'is-active': route.path === item.path }"
              :aria-current="route.path === item.path ? 'page' : undefined"
              @click="navigate(item.path)"
            >
              <el-icon :size="19"><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
              <el-icon v-if="route.path === item.path" class="nav-arrow" :size="15"><ArrowRight /></el-icon>
            </button>
          </nav>

          <div class="sidebar-separator"></div>
          <p class="menu-caption">支持</p>
          <nav class="side-nav" aria-label="帮助导航">
            <button
              type="button"
              class="nav-item"
              :class="{ 'is-active': route.path === '/help' }"
              :aria-current="route.path === '/help' ? 'page' : undefined"
              @click="navigate('/help')"
            >
              <el-icon :size="19"><ChatLineRound /></el-icon>
              <span>使用帮助</span>
              <el-icon v-if="route.path === '/help'" class="nav-arrow" :size="15"><ArrowRight /></el-icon>
            </button>
          </nav>

          <div class="sidebar-note">
            <span class="note-symbol"><el-icon :size="20"><Moon /></el-icon></span>
            <strong>让研究更专注</strong>
            <p>把时间留给探索，空间交给我们安排。</p>
          </div>
          <div class="sidebar-footer">© {{ new Date().getFullYear() }} SmartLab</div>
        </div>
      </aside>

      <main class="main-content" id="main-content">
        <div class="content-wrap">
          <div v-if="!route.meta.hideContentTopline" class="content-topline">
            <span class="breadcrumb">工作空间 <span>/</span> {{ route.meta.title || '工作台' }}</span>
            <span class="topline-label"><span class="status-dot"></span> 空间预约服务</span>
          </div>
          <router-view />
        </div>
      </main>
    </div>

    <el-dialog v-model="profileOpen" class="profile-dialog" title="个人简介" width="min(880px, 94vw)" :append-to-body="true">
      <el-form ref="profileFormRef" v-loading="profileLoading" :model="profileForm" :rules="profileRules" label-position="top" class="profile-form" @submit.prevent="saveProfile">
        <div class="profile-grid">
          <div class="profile-fields">
            <div class="profile-section-intro">
              <h3>基本资料</h3>
              <p>管理你的公开名称与联系方式</p>
            </div>
            <div class="profile-role-section" aria-label="账户角色（不可修改）">
              <span class="profile-role-label">账户角色</span>
              <div class="profile-role-display">
                <span class="profile-role-mark" aria-hidden="true"><img class="profile-field-icon" :src="roleIconUrl" alt="" /></span>
                <span class="profile-role-value">{{ profileRole || '暂未获取' }}</span>
                <span class="profile-role-readonly">不可修改</span>
              </div>
            </div>
            <div class="profile-editable-fields">
              <el-form-item label="用户名" prop="username">
                <el-input v-model="profileForm.username" maxlength="50">
                  <template #prefix><span class="profile-role-mark profile-field-mark" aria-hidden="true"><img class="profile-field-icon" :src="usernameIconUrl" alt="" /></span></template>
                </el-input>
              </el-form-item>
              <p class="profile-field-hint">你的名字会显示在页面顶部的账户区域。</p>
              <el-form-item label="邮箱" prop="email">
                <el-input v-model="profileForm.email" type="email" maxlength="50">
                  <template #prefix><span class="profile-role-mark profile-field-mark" aria-hidden="true"><img class="profile-field-icon" :src="emailIconUrl" alt="" /></span></template>
                </el-input>
              </el-form-item>
              <el-form-item label="手机号" prop="phone">
                <el-input v-model="profileForm.phone" maxlength="50" placeholder="选填">
                  <template #prefix><span class="profile-role-mark profile-field-mark" aria-hidden="true"><img class="profile-field-icon" :src="phoneIconUrl" alt="" /></span></template>
                </el-input>
              </el-form-item>
            </div>
          </div>
          <div class="profile-picture-panel">
            <div class="profile-section-intro profile-picture-intro"><h3>个人头像</h3><p>展示在账户区域的图片</p></div>
            <AvatarEditor v-slot="{ previewUrl }" v-model="avatarFile" :active="profileOpen"
              :disabled="profileLoading || profileSaving">
              <div class="profile-picture" aria-label="当前头像预览">
                <img v-if="previewUrl || profileForm.avatar" :src="previewUrl || profileForm.avatar" alt="头像预览" />
                <span v-else>{{ profileAvatarInitial }}</span>
              </div>
            </AvatarEditor>
            <p class="avatar-file-hint">{{ avatarFile?.name || '支持 PNG、JPG、GIF、WebP，最大 5 MB' }}</p>
          </div>
        </div>
        <div class="profile-footer">
          <p class="profile-local-note">选择图片后可预览，点击保存会上传头像并更新资料。</p>
          <div class="profile-actions"><el-button @click="profileOpen = false">取消</el-button><el-button type="primary" native-type="submit" :loading="profileSaving" :disabled="profileLoading">保存</el-button></div>
        </div>
      </el-form>
    </el-dialog>


    <el-dialog v-model="privacyOpen" title="隐私" class="privacy-dialog" width="min(460px, 92vw)" append-to-body align-center destroy-on-close :close-on-click-modal="false" :show-close="!passwordSaving" :close-on-press-escape="!passwordSaving">
      <div class="privacy-intro">
        <div>
          <h3>修改密码</h3>
          <p>输入旧密码，然后输入并确认新密码。</p>
        </div>
        <img class="privacy-illustration" :src="privacyShieldUrl" alt="" />
      </div>
      <el-form label-position="top" :disabled="passwordSaving" @submit.prevent="submitPasswordChange">
        <el-form-item label="旧密码">
          <el-input v-model="passwordForm.oldPassword" type="password" autocomplete="current-password" placeholder="请输入旧密码" size="large" show-password>
            <template #prefix><img class="privacy-field-icon" :src="passwordLockUrl" alt="" /></template>
          </el-input>
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="passwordForm.newPassword" type="password" autocomplete="new-password" placeholder="请输入新密码" size="large" show-password>
            <template #prefix><img class="privacy-field-icon" :src="passwordKeyUrl" alt="" /></template>
          </el-input>
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="passwordForm.confirm_password" type="password" autocomplete="new-password" placeholder="请再次输入新密码" size="large" show-password>
            <template #prefix><img class="privacy-field-icon" :src="passwordKeyUrl" alt="" /></template>
          </el-input>
        </el-form-item>
        <div class="privacy-footer">
          <p>提交后，服务器会验证旧密码并确认两次输入的新密码是否一致。</p>
          <div class="profile-actions">
            <el-button @click="privacyOpen = false">取消</el-button>
            <el-button type="primary" native-type="submit" :loading="passwordSaving">更新密码</el-button>
          </div>
        </div>
      </el-form>
    </el-dialog>

    <el-dialog v-model="settingsOpen" title="设置" width="min(400px, 92vw)" :append-to-body="true">
      <div class="settings-row"><span>顶部显示日期</span><el-switch :model-value="showDate" @update:model-value="toggleDate" /></div>
    </el-dialog>

    <el-drawer v-model="mobileMenuOpen" direction="ltr" size="min(290px, 85vw)" :with-header="false" class="mobile-drawer">
      <div class="drawer-brand">Smart<span>Lab</span></div>
      <p class="menu-caption">工作空间</p>
      <nav class="side-nav" aria-label="移动端主导航">
        <button
          v-for="item in navigation"
          :key="item.path"
          type="button"
          class="nav-item"
          :class="{ 'is-active': route.path === item.path }"
          @click="navigate(item.path)"
        >
          <el-icon :size="19"><component :is="item.icon" /></el-icon>{{ item.label }}
        </button>
        <button type="button" class="nav-item" :class="{ 'is-active': route.path === '/help' }" @click="navigate('/help')">
          <el-icon :size="19"><ChatLineRound /></el-icon>使用帮助
        </button>
      </nav>
    </el-drawer>
  </div>
</template>
