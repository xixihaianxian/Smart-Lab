<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { clearLogin } from '@/auth/session'
import searchIconUrl from '@/assets/icons/search.svg'
import previousPageIconUrl from '@/assets/icons/page-previous.svg'
import nextPageIconUrl from '@/assets/icons/page-next.svg'
import adminRoleIconUrl from '@/assets/icons/role.svg'
import studentRoleIconUrl from '@/assets/icons/role-student.svg'
import defaultRoleIconUrl from '@/assets/icons/username.svg'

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

const roleIcons = new Map([
  ['admin', adminRoleIconUrl],
  ['student', studentRoleIconUrl],
])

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
    if (request.signal.aborted) return

    if (response.status === 403 || (response.status === 401 && result?.detail === 'user role not accepted')) {
      ElMessage.warning('只有管理员可以进入用户管理。')
      await router.replace({ name: 'home' })
      return
    }
    if (response.status === 401) {
      clearLogin()
      await router.replace({ name: 'login' })
      ElMessage.warning('登录已失效，请重新登录。')
      return
    }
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

function searchUsers() {
  return loadUsers(1, searchName.value.trim())
}

function turnPage(step) {
  return loadUsers(currentPage.value + step, appliedName.value, { paging: true })
}

onMounted(searchUsers)
onBeforeUnmount(() => pendingRequest?.abort())
</script>

<template>
  <main class="management-page">
    <header class="management-header">
      <router-link class="management-back" :to="{ name: 'home' }">
        <el-icon aria-hidden="true"><ArrowLeft /></el-icon>
        返回工作台
      </router-link>
      <form class="management-search" role="search" aria-label="搜索用户" @submit.prevent="searchUsers">
        <el-input v-model="searchName" aria-label="用户姓名" placeholder="输入姓名搜索" size="large" clearable>
          <template #prefix><img class="management-search-icon" :src="searchIconUrl" alt="" /></template>
        </el-input>
        <el-button type="primary" native-type="submit" size="large" :loading="loading">搜索</el-button>
      </form>
    </header>

    <section class="management-directory" aria-labelledby="management-list-title" :aria-busy="loading">
      <div class="management-directory-heading">
        <h1 id="management-list-title">用户列表</h1>
      </div>
      <p v-if="loading && !hasLoaded" class="management-state" role="status">正在加载用户列表…</p>
      <div v-else-if="error" class="management-state">
        <el-alert :title="error" type="error" show-icon :closable="false" />
      </div>
      <template v-else-if="hasLoaded">
        <div class="management-table-stage">
          <Transition :name="pageTransition">
            <div :key="currentPage" class="management-table-page">
              <el-table :data="users" empty-text="暂无用户" stripe aria-label="用户列表">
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
              </el-table>
            </div>
          </Transition>
        </div>
        <nav class="management-pagination" aria-label="用户列表分页">
          <button class="management-page-button" type="button" aria-label="上一页" :disabled="loading || currentPage === 1" @click="turnPage(-1)">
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
          <button class="management-page-button" type="button" aria-label="下一页" :disabled="loading" @click="turnPage(1)">
            <img :src="nextPageIconUrl" alt="" />
          </button>
        </nav>
      </template>
    </section>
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
.management-search {
  --el-color-primary: #28754e;
  --el-color-primary-light-3: #398c60;
  --el-color-primary-light-5: #79ae8e;
  --el-color-primary-dark-2: #1e5d3d;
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
.management-directory-heading { padding: 20px clamp(16px, 3vw, 28px); }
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
