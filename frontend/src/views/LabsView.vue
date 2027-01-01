<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Aim, Check, Clock, Document, Location, Minus, Tools, User } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { clearLogin } from '@/auth/session'
import labIcon from '@/assets/icons/lab-flask.svg'
import defaultLabPoster from '@/assets/icons/default-lab-poster.svg'
import searchIcon from '@/assets/icons/search.svg'
import previousIcon from '@/assets/icons/page-previous.svg'
import nextIcon from '@/assets/icons/page-next.svg'

const router = useRouter()
const pageSize = 10
const statusLabels = new Map([
  ['open', '开放'],
  ['closed', '暂停开放'],
  ['maintenance', '维修中'],
])
const statusIcons = { open: Check, notice: Tools, closed: Minus }
const page = ref(1)
const labs = ref([])
const loading = ref(true)
const error = ref('')
const searchKey = ref('')
const appliedKey = ref('')
const dateWindow = ref(getDateWindow())
const selectedDate = ref(dateWindow.value[0])
const calendarRef = ref(null)
const calendarVersion = ref(0)
const displayedLabs = computed(() => labs.value.map(({ lab, notice }) => ({
  lab,
  schedule: describeSchedule(lab, notice?.scheduleDate === selectedDate.value ? notice : null),
})))
let request
let retryLoad

function dateKey(date) {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

function getDateWindow(now = new Date()) {
  return [0, 1, 2].map((offset) => {
    const date = new Date(now)
    date.setDate(date.getDate() + offset)
    return dateKey(date)
  })
}

function disableDate(date) {
  return !dateWindow.value.includes(dateKey(date))
}

function selectDate(value) {
  dateWindow.value = getDateWindow()
  const nextDate = dateWindow.value.includes(value) ? value : dateWindow.value[0]
  if (nextDate === selectedDate.value) return

  selectedDate.value = nextDate
  request?.abort()
  page.value = 1
  labs.value = []
  return loadLabs(1, appliedKey.value)
}

function onCalendarVisibility(visible) {
  if (visible) selectDate(selectedDate.value)
}

async function goToToday() {
  selectDate(dateKey(new Date()))
  // Recreate the panel to reset its month/year view even if today was already selected.
  calendarVersion.value += 1
  await nextTick()
  calendarRef.value?.focus()
  calendarRef.value?.handleOpen()
}

function formatTime(time) {
  return time.slice(0, 5)
}

function showDefaultPoster({ currentTarget }) {
  if (currentTarget.getAttribute('src') === defaultLabPoster) return
  currentTarget.alt = '默认海报'
  currentTarget.src = defaultLabPoster
}

function describeSchedule(lab, notice) {
  const status = notice?.noticeStatus?.trim() || lab.status?.trim() || ''
  const openTime = notice ? notice.noticeOpenTime : lab.openTime
  const closeTime = notice ? notice.noticeCloseTime : lab.closeTime
  return {
    start: openTime ? formatTime(openTime) : '',
    end: closeTime ? formatTime(closeTime) : '',
    badge: statusLabels.get(status) ?? (status || '状态未知'),
    tone: status === 'open' ? 'open' : status === 'maintenance' ? 'notice' : 'closed',
  }
}

function searchLabs() {
  return loadLabs(1, searchKey.value.trim())
}

function resetSearch() {
  searchKey.value = ''
  return searchLabs()
}

function turnPage(step) {
  return loadLabs(page.value + step, appliedKey.value, { paging: true })
}

async function loadLabs(nextPage = 1, key = appliedKey.value, { paging = false, date = selectedDate.value } = {}) {
  if ((request && !request.signal.aborted) || nextPage < 1) return
  const controller = new AbortController()
  const token = localStorage.getItem('token')
  request = controller
  retryLoad = () => loadLabs(nextPage, key, { paging, date })
  loading.value = true
  error.value = ''

  try {
    const params = new URLSearchParams({ page: nextPage, page_size: pageSize })
    const response = await fetch(`/api/lab/display?${params}`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ keyWord: key || null, currentDateTime: date }),
      signal: controller.signal,
    })
    if (controller.signal.aborted || localStorage.getItem('token') !== token) return
    if (response.status === 401) {
      clearLogin()
      ElMessage.warning('登录已失效，请重新登录。')
      await router.replace({ name: 'login' })
      return
    }
    const result = await response.json()
    if (controller.signal.aborted || localStorage.getItem('token') !== token) return
    if (!response.ok || result?.status !== 200) throw new Error('Lab list request failed')

    const { data } = result
    const emptyData = data == null || (typeof data === 'object' && Object.keys(data).length === 0)
    const entries = emptyData ? [] : data.display
    if (!Array.isArray(entries)) throw new Error('Invalid lab list')
    if (!entries.length) {
      if (!paging) {
        labs.value = []
        page.value = 1
        appliedKey.value = key
      }
      if (paging || !key) {
        ElMessage.warning(nextPage < page.value ? '上一页没有数据。' : '没有更多数据了。')
      }
      return
    }

    labs.value = entries
    page.value = nextPage
    appliedKey.value = key
  } catch {
    if (!controller.signal.aborted) error.value = '无法加载实验室，请稍后重试。'
  } finally {
    if (request === controller) {
      request = undefined
      loading.value = false
    }
  }
}

onMounted(() => loadLabs())
onBeforeUnmount(() => request?.abort())
</script>

<template>
  <section class="labs-page" aria-labelledby="labs-directory-title" :aria-busy="loading">
    <div class="labs-date-bar" @selectstart.prevent>
      <label class="labs-date-label" for="labs-reservation-date">预约时间</label>
      <el-date-picker
        :key="calendarVersion"
        ref="calendarRef"
        id="labs-reservation-date"
        class="labs-date-picker"
        :model-value="selectedDate"
        type="date"
        format="YYYY 年 MM 月 DD 日"
        value-format="YYYY-MM-DD"
        popper-class="labs-date-popper"
        placement="bottom-end"
        :disabled-date="disableDate"
        :editable="false"
        :clearable="false"
        @update:model-value="selectDate"
        @visible-change="onCalendarVisibility"
      >
        <template #sidebar="{ class: sidebarClass }">
          <div :class="sidebarClass">
            <button
              type="button"
              class="labs-calendar-today"
              aria-label="回到今天"
              title="回到今天"
              @click="goToToday"
            >
              <el-icon aria-hidden="true"><Aim /></el-icon>
            </button>
          </div>
        </template>
      </el-date-picker>
    </div>
    <div class="labs-toolbar">
      <h1 id="labs-directory-title">实验室列表</h1>
      <form class="labs-search" role="search" aria-label="搜索实验室" @submit.prevent="searchLabs">
        <el-input v-model="searchKey" aria-label="实验室名称" placeholder="输入实验室名称" :disabled="loading">
          <template #prefix><img :src="searchIcon" width="18" height="18" alt="" /></template>
        </el-input>
        <el-button type="primary" native-type="submit" :disabled="loading">搜索</el-button>
        <el-button v-if="searchKey || appliedKey" native-type="button" :disabled="loading" @click="resetSearch">重置</el-button>
      </form>
    </div>

    <div v-if="appliedKey" class="labs-filter" role="status">
      <span>搜索结果</span><strong>{{ appliedKey }}</strong>
    </div>
    <div v-if="loading && !labs.length" class="labs-feedback labs-loading" role="status">
      <span class="labs-spinner" aria-hidden="true"></span>
      正在加载实验室…
    </div>
    <div v-if="error" class="labs-feedback labs-error" role="alert">
      <span>{{ error }}</span>
      <el-button @click="retryLoad()">重试</el-button>
    </div>
    <div v-if="!loading && !error && !labs.length" class="labs-feedback labs-empty">
      <span class="lab-mark" aria-hidden="true"><img :src="appliedKey ? searchIcon : labIcon" width="24" height="24" alt="" /></span>
      <div role="status">
        <h2>{{ appliedKey ? '未找到符合条件的实验室' : '暂无实验室' }}</h2>
        <p v-if="appliedKey">试试输入更短的名称，或查看全部实验室。</p>
      </div>
      <el-button v-if="appliedKey" @click="resetSearch">查看全部</el-button>
    </div>

    <div v-if="labs.length" class="lab-table-scroll" role="region" aria-label="实验室表格滚动区域" tabindex="0">
      <table class="lab-table" aria-labelledby="labs-directory-title">
        <colgroup>
          <col class="lab-col-name" />
          <col class="lab-col-poster" />
          <col class="lab-col-description" />
          <col class="lab-col-location" />
          <col class="lab-col-capacity" />
          <col class="lab-col-schedule" />
          <col class="lab-col-status" />
        </colgroup>
        <thead>
          <tr>
            <th scope="col">实验室</th>
            <th scope="col" class="lab-poster-cell">海报</th>
            <th scope="col">介绍</th>
            <th scope="col">位置</th>
            <th scope="col" class="lab-capacity">容量</th>
            <th scope="col">
              <span class="lab-time-heading"><el-icon aria-hidden="true"><Clock /></el-icon>开放时间</span>
            </th>
            <th scope="col" class="lab-status">状态</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="({ lab, schedule }, index) in displayedLabs"
            :key="`${page}-${index}`"
            :class="`lab-row--${schedule.tone}`"
          >
            <th scope="row">
              <div class="lab-name">{{ lab.labName }}</div>
            </th>
            <td class="lab-poster-cell">
              <img
                class="lab-poster"
                :src="lab.poster?.trim() || defaultLabPoster"
                :alt="lab.poster?.trim() ? `${lab.labName}的海报` : '默认海报'"
                width="64"
                height="45"
                loading="lazy"
                @error="showDefaultPoster"
              />
            </td>
            <td>
              <el-tooltip
                v-if="lab.description"
                :trigger="['hover', 'click']"
                :show-after="160"
                placement="top"
                effect="light"
              >
                <template #content><span class="lab-description-full">{{ lab.description }}</span></template>
                <button type="button" class="lab-description">
                  <el-icon aria-hidden="true"><Document /></el-icon>
                  <span class="lab-description-text">{{ lab.description }}</span>
                </button>
              </el-tooltip>
              <span v-else class="lab-muted">暂无介绍</span>
            </td>
            <td>
              <div class="lab-location">
                <el-icon aria-hidden="true"><Location /></el-icon>
                <span>{{ lab.location || '位置待定' }}</span>
              </div>
            </td>
            <td class="lab-capacity">
              <span class="lab-capacity-value">
                <el-icon aria-hidden="true"><User /></el-icon>
                <span><strong>{{ lab.capacity }}</strong> 人</span>
              </span>
            </td>
            <td>
              <span v-if="schedule.start && schedule.end" class="lab-time-range">
                <time class="lab-time-start" :datetime="schedule.start">{{ schedule.start }}</time>
                <span class="lab-time-divider">–</span>
                <time class="lab-time-end" :datetime="schedule.end">{{ schedule.end }}</time>
              </span>
              <span v-else class="lab-muted">—</span>
            </td>
            <td class="lab-status">
              <span class="lab-badge" :class="`lab-badge--${schedule.tone}`">
                <el-icon aria-hidden="true"><component :is="statusIcons[schedule.tone]" /></el-icon>
                <span>{{ schedule.badge }}</span>
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="labs.length" class="labs-footer">
      <nav class="labs-pagination" aria-label="实验室列表分页">
        <el-button :disabled="page === 1" :aria-disabled="loading || page === 1" @click="turnPage(-1)">
          <img :src="previousIcon" width="16" height="16" alt="" />上一页
        </el-button>
        <span class="labs-page-number" aria-current="page">第 {{ page }} 页</span>
        <el-button :aria-disabled="loading" @click="turnPage(1)">
          下一页<img :src="nextIcon" width="16" height="16" alt="" />
        </el-button>
      </nav>
    </div>
  </section>
</template>

<style scoped>
.labs-page {
  --lab-ink: #1b3a2d;
  --lab-muted: #516b5e;
  --lab-green: #286748;
  --lab-line: #dce9df;
  --lab-wash: #ebf5ee;
  --lab-gutter: clamp(14px, 2cqi, 24px);
  --el-color-primary: #28754e;
  --el-color-primary-light-3: #307f55;
  --el-color-primary-light-5: #79ae8e;
  --el-color-primary-light-7: #b8d9c2;
  --el-color-primary-light-9: #eaf5ee;
  --el-color-primary-dark-2: #1e5d3d;
  container-type: inline-size;
  color: var(--lab-ink);
  padding-bottom: 12px;
}
.labs-date-bar {
  --labs-date-height: 38px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 0 8px;
  margin-bottom: 12px;
}
.labs-date-label {
  display: inline-flex;
  align-items: center;
  height: var(--labs-date-height);
  color: var(--lab-muted);
  font-size: 14px;
  font-weight: 650;
  line-height: 1;
  cursor: pointer;
}
.labs-date-bar :deep(.labs-date-picker.el-input) {
  --el-input-height: var(--labs-date-height);
  width: min(176px, 100%);
  min-width: 0;
  height: var(--labs-date-height);
}
.labs-date-bar :deep(.el-input__wrapper) {
  align-items: center;
  padding: 0;
  background: transparent;
  box-shadow: none;
  cursor: pointer;
}
.labs-date-bar :deep(.el-input__wrapper:focus-within) {
  box-shadow: none;
}
.labs-date-bar :deep(.el-input__inner) {
  color: var(--lab-ink);
  cursor: pointer;
  caret-color: transparent;
}
:global(#app .labs-date-picker .el-input__inner) {
  -webkit-user-select: none;
  user-select: none;
}
.labs-date-bar :deep(.el-input__wrapper:focus-within .el-input__icon) { color: #173e2d; }
.labs-date-bar :deep(.el-input__icon) { color: var(--lab-green); }
:global(.labs-date-popper) {
  --el-color-primary: #205d40;
  --el-color-primary-light-9: #eaf5ee;
  border-radius: 14px;
  box-shadow: 0 10px 26px #1b3a2d1a;
}
:global(.labs-date-popper .el-date-picker.has-sidebar) {
  width: min(322px, calc(100vw - 24px));
  border-radius: inherit;
}
:global(.labs-date-popper .el-date-picker__header-label) {
  color: #1b3a2d;
  font-weight: 650;
}
:global(.labs-date-popper .el-picker-panel__body-wrapper) { display: flex; flex-direction: column; }
:global(.labs-date-popper .el-picker-panel__sidebar) {
  position: static;
  order: 1;
  width: auto;
  padding: 8px 12px;
  border: 0;
  border-top: 1px solid #dce9df;
}
:global(.labs-date-popper .el-picker-panel__sidebar + .el-picker-panel__body) { margin: 0; }
:global(.labs-date-popper .el-date-picker .el-picker-panel__content) { width: auto; }
:global(.labs-date-popper .el-date-table td .el-date-table-cell) {
  height: 34px;
  padding: 1px 0;
}
:global(.labs-date-popper .el-date-table td .el-date-table-cell__text) {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  font-variant-numeric: tabular-nums;
  line-height: 32px;
}
:global(.labs-date-popper .el-date-table td:not(.disabled) .el-date-table-cell__text) {
  background: #e4f3e9;
  color: #286748;
  font-weight: 650;
}
:global(.labs-date-popper .el-date-table td:not(.disabled):hover .el-date-table-cell__text) {
  background: #cfe9d9;
}
:global(.labs-date-popper .el-date-table td.current:not(.disabled) .el-date-table-cell__text) {
  background: #205d40;
  color: #fff;
}
:global(.labs-date-popper .el-date-table td.disabled .el-date-table-cell) { background: transparent; }
:global(.labs-date-popper .el-date-table td.disabled .el-date-table-cell__text) {
  background: #edf0ee;
  color: #69756e;
}
:global(.labs-date-popper .el-date-table td:not(.disabled):focus-visible .el-date-table-cell__text) {
  outline: 2px solid #28754e;
  outline-offset: 1px;
}
.labs-calendar-today {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  margin-inline-start: auto;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: #eaf5ee;
  color: #286748;
  font-size: 18px;
  cursor: pointer;
}
.labs-calendar-today:hover { background: #daeee0; color: #225b3d; }
.labs-calendar-today:focus-visible { outline: 2px solid #28754e; outline-offset: 2px; }
.labs-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px 24px;
  padding: 14px var(--lab-gutter);
  border: 1px solid var(--lab-line);
  border-radius: 14px;
  background: #fff;
}
.labs-toolbar h1 {
  margin: 0;
  color: var(--lab-ink);
  font-size: clamp(21px, 2.6cqi, 26px);
  font-weight: 750;
  line-height: 1.3;
}
.labs-search { display: flex; width: min(100%, 350px); align-items: center; gap: 8px; }
.labs-search :deep(.el-input) {
  flex: 1;
  min-width: 0;
  --el-input-bg-color: #f6faf7;
  --el-input-border-color: #d3e2d7;
  --el-input-hover-border-color: #8cac97;
  --el-input-placeholder-color: var(--lab-muted);
}
.labs-search :deep(.el-input__wrapper) { min-height: 40px; border-radius: 9px; }
.labs-search :deep(.el-button) { flex: none; margin: 0; min-height: 40px; padding-inline: 14px; border-radius: 9px; }
.labs-filter {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 5px 9px;
  margin: 12px 0 0;
  padding-inline: var(--lab-gutter);
  color: var(--lab-muted);
  font-size: 13px;
  overflow-wrap: anywhere;
}
.labs-filter strong { max-width: 100%; padding: 3px 9px; border-radius: 6px; background: var(--lab-wash); color: var(--lab-green); }
.lab-table-scroll {
  margin-top: 12px;
  overflow-x: auto;
  border: 1px solid var(--lab-line);
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 2px 4px #1b3a2d06;
}
.lab-table-scroll:focus-visible { outline: 2px solid var(--lab-green); outline-offset: 2px; }
.lab-table { width: 100%; min-width: 880px; table-layout: fixed; border-collapse: collapse; font-size: 13px; }
.lab-col-name { width: 16%; }
.lab-col-poster { width: 96px; }
.lab-col-location { width: 15%; }
.lab-col-capacity { width: 10%; }
.lab-col-schedule { width: 17%; }
.lab-col-status { width: 110px; }
.lab-table :is(th, td) { padding: 12px clamp(10px, 1.5cqi, 18px); text-align: start; vertical-align: middle; }
.lab-table thead th { background: #edf5ef; color: var(--lab-green); font-weight: 700; }
.lab-table tbody :is(th, td) { border-top: 1px solid var(--lab-line); }
.lab-table tbody tr {
  background-image: linear-gradient(var(--lab-row-highlight), var(--lab-row-highlight));
  background-position: left center;
  background-repeat: no-repeat;
  background-size: 0% 100%;
  transition: background-size 220ms ease-out;
}
.lab-table tbody tr:nth-child(even) { background-color: #fbfdfa; }
.lab-row--open { --lab-row-highlight: #f3f9f4; }
.lab-row--notice { --lab-row-highlight: #fdf6e6; }
.lab-row--closed { --lab-row-highlight: #f0f2f1; }
.lab-table tbody tr:is(:hover, :focus-within) { background-size: 100% 100%; }
.lab-table .lab-capacity { text-align: center; white-space: nowrap; font-variant-numeric: tabular-nums; }
.lab-table .lab-poster-cell { padding-inline: 12px; text-align: center; }
.lab-table .lab-status { padding-inline: 8px; text-align: center; overflow-wrap: anywhere; }
.lab-mark {
  display: grid;
  place-items: center;
  flex: none;
  width: 42px;
  height: 42px;
  border: 1px solid #d6e7da;
  border-radius: 12px;
  background: var(--lab-wash);
}
.lab-poster {
  display: block;
  width: 64px;
  height: 45px;
  margin-inline: auto;
  border: 1px solid #d6e7da;
  border-radius: 8px;
  background: var(--lab-wash);
  object-fit: cover;
}
.lab-name {
  color: var(--lab-ink);
  font-size: 15px;
  font-weight: 700;
  line-height: 1.4;
  overflow-wrap: anywhere;
}
.lab-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 8px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 650;
  line-height: 1.3;
}
.lab-badge .el-icon { flex: none; font-size: 13px; }
.lab-badge--open { color: var(--lab-green); background: #d9eddf; }
.lab-badge--notice { color: #82521b; background: #f5e6c4; }
.lab-badge--closed { color: #526059; background: #e0e5e2; }
.lab-description {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  padding: 4px 0;
  border: 0;
  border-radius: 3px;
  background: transparent;
  color: var(--lab-muted);
  cursor: help;
  text-align: start;
}
.lab-description-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.lab-description:hover, .lab-description:focus-visible { color: var(--lab-green); }
.lab-description-full {
  display: block;
  max-width: min(360px, calc(100vw - 48px));
  line-height: 1.6;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.lab-muted, .lab-location { color: var(--lab-muted); }
.lab-location { display: flex; align-items: baseline; gap: 6px; line-height: 1.5; overflow-wrap: anywhere; }
.lab-time-heading, .lab-capacity-value { display: inline-flex; align-items: center; gap: 5px; }
.lab-description .el-icon, .lab-location .el-icon, .lab-time-heading .el-icon, .lab-capacity-value .el-icon {
  flex: none;
  color: var(--lab-green);
  font-size: 15px;
}
.lab-location .el-icon { align-self: start; margin-top: 2px; }
.lab-capacity-value { color: var(--lab-muted); }
.lab-capacity-value strong { color: var(--lab-ink); font-weight: 700; }
.lab-time-range {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.lab-time-range time { padding: 4px 7px; border-radius: 6px; }
.lab-time-start { background: #e2f2e7; color: #245f42; }
.lab-time-end { background: #faeedc; color: #784d20; }
.lab-time-divider { color: var(--lab-muted); font-weight: 400; }
.labs-feedback {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 14px var(--lab-gutter);
  border: 1px solid var(--lab-line);
  border-radius: 14px;
  background: #fff;
  color: var(--lab-muted);
  font-size: 13px;
}
.labs-loading, .labs-empty { justify-content: center; min-height: 136px; }
.labs-spinner { width: 16px; height: 16px; border: 2px solid #cde4d4; border-top-color: var(--lab-green); border-radius: 50%; animation: lab-spin 0.9s linear infinite; }
@keyframes lab-spin { to { transform: rotate(1turn); } }
@media (prefers-reduced-motion: reduce) { .labs-spinner { animation: none; } }
.labs-error { flex-wrap: wrap; justify-content: space-between; }
.labs-empty { flex-direction: column; gap: 10px; padding-block: 24px; text-align: center; }
.labs-empty h2 { margin: 0; color: var(--lab-ink); font-size: 16px; }
.labs-empty p { margin: 6px 0 0; }
.labs-footer { display: flex; justify-content: flex-end; padding-top: 16px; }
.labs-pagination {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
  gap: 4px;
  padding: 4px;
  border: 1px solid var(--lab-line);
  border-radius: 12px;
  background: #fff;
}
.labs-pagination :deep(.el-button) { margin: 0; height: 36px; padding-inline: 10px; border: 0; border-radius: 8px; }
.labs-pagination :deep(.el-button > span) { gap: 4px; }
.labs-pagination :deep(.el-button[aria-disabled='true']) { opacity: 0.55; cursor: not-allowed; }
.labs-page-number { padding: 7px 9px; border-radius: 7px; background: var(--lab-wash); color: var(--lab-green); font-size: 13px; font-weight: 700; font-variant-numeric: tabular-nums; }
@container (max-width: 580px) {
  .labs-search { width: 100%; }
  .labs-footer { justify-content: center; }
}
@container (max-width: 350px) {
  .labs-search { flex-wrap: wrap; }
  .labs-search :deep(.el-input) { flex-basis: 100%; }
}
</style>
