<template>
  <div class="art-full-height spider-task-page">
    <section class="spider-hero">
      <div>
        <p class="spider-hero__eyebrow">AutoSpider Studio</p>
        <h2 class="spider-hero__title">可视化爬虫任务台</h2>
        <p class="spider-hero__desc">
          用流程编排管理 HTTP 请求、浏览器采集、数据提取与存储节点，让采集流程更稳定、更容易复用。
        </p>
      </div>
      <div class="spider-hero__actions">
        <ElButton type="primary" @click="handleCreate">
          <Icon icon="ri:add-large-line" class="mr-1" />
          新建任务
        </ElButton>
        <ElButton @click="loadTasks">
          <Icon icon="ri:refresh-line" class="mr-1" />
          刷新列表
        </ElButton>
      </div>
    </section>

    <div class="spider-overview-grid">
      <ElCard v-for="item in overviewCards" :key="item.label" shadow="hover" class="overview-card">
        <div class="overview-card__top">
          <span class="overview-card__icon" :style="{ color: item.color, background: item.bg }">
            <Icon :icon="item.icon" />
          </span>
          <span class="overview-card__label">{{ item.label }}</span>
        </div>
        <div class="overview-card__value">{{ item.value }}</div>
        <div class="overview-card__hint">{{ item.hint }}</div>
      </ElCard>
    </div>

    <ElCard class="art-table-card task-table-card" shadow="never">
      <template #header>
        <div class="task-table-card__header">
          <div>
            <h3>任务列表</h3>
            <p>当前共 {{ tasks.length }} 个流程任务，可直接编辑、运行或删除。</p>
          </div>
          <ElInput v-model="keyword" placeholder="搜索任务名称" clearable class="task-search">
            <template #prefix>
              <Icon icon="ri:search-line" />
            </template>
          </ElInput>
        </div>
      </template>

      <ArtTable
        :loading="loading"
        :data="filteredTasks"
        :columns="columns"
        :pagination="pagination"
        @pagination:size-change="handleSizeChange"
        @pagination:current-change="handleCurrentChange"
      />
    </ElCard>

    <ElDialog v-model="scheduleDialogVisible" title="定时任务配置" width="620px">
      <ElForm label-position="top">
        <ElFormItem label="启用定时任务">
          <ElSwitch v-model="scheduleForm.schedule_enabled" />
        </ElFormItem>
        <ElFormItem label="调度类型">
          <ElSelect v-model="scheduleForm.type">
            <ElOption label="间隔执行" value="interval" />
            <ElOption label="每日执行" value="daily" />
            <ElOption label="Cron 表达式" value="cron" />
          </ElSelect>
        </ElFormItem>
        <ElFormItem v-if="scheduleForm.type === 'interval'" label="间隔分钟">
          <ElInput v-model="scheduleForm.interval_minutes" placeholder="例如 30" />
        </ElFormItem>
        <ElFormItem v-if="scheduleForm.type === 'daily'" label="每日时间">
          <ElInput v-model="scheduleForm.daily_time" placeholder="例如 09:30" />
        </ElFormItem>
        <ElFormItem v-if="scheduleForm.type === 'cron'" label="Cron 表达式">
          <ElInput v-model="scheduleForm.cron_expression" placeholder="例如 0 */2 * * *" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="scheduleDialogVisible = false">取消</ElButton>
        <ElButton type="primary" @click="saveSchedule">保存</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
import { computed, h, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElButton, ElDialog, ElForm, ElFormItem, ElInput, ElMessage, ElMessageBox, ElOption, ElSelect, ElSwitch, ElTag } from 'element-plus'
import { Icon } from '@iconify/vue'
import type { ColumnOption } from '@/types/component'
import type { SpiderTask, SpiderTaskStatus } from '@/types/spider'
import {
  createEmptyFlowData,
  createSpiderTask,
  deleteSpiderTask,
  fetchSpiderTasks,
  runSpiderTask,
  updateSpiderTask
} from '@/api/spider'

defineOptions({ name: 'SpiderTasksPage' })

const router = useRouter()
const loading = ref(false)
const tasks = ref<SpiderTask[]>([])
const keyword = ref('')
const pagination = ref({ current: 1, size: 10, total: 0 })
const scheduleDialogVisible = ref(false)
const activeTaskId = ref<number | null>(null)
const scheduleForm = reactive({
  schedule_enabled: false,
  type: 'interval',
  interval_minutes: '30',
  daily_time: '09:30',
  cron_expression: '0 */2 * * *'
})

const statusMap: Record<SpiderTaskStatus, { label: string; type: 'info' | 'warning' | 'success' | 'danger' }> = {
  draft: { label: '草稿', type: 'info' },
  running: { label: '运行中', type: 'warning' },
  paused: { label: '已暂停', type: 'warning' },
  completed: { label: '已完成', type: 'success' },
  failed: { label: '执行失败', type: 'danger' }
}

const filteredTasks = computed(() => {
  const list = tasks.value.filter((item) => item.name.toLowerCase().includes(keyword.value.trim().toLowerCase()))
  pagination.value.total = list.length
  const start = (pagination.value.current - 1) * pagination.value.size
  const end = start + pagination.value.size
  return list.slice(start, end)
})

const overviewCards = computed(() => {
  const counts = tasks.value.reduce(
    (acc, item) => {
      acc[item.status] += 1
      return acc
    },
    { draft: 0, running: 0, completed: 0, failed: 0, paused: 0 } as Record<SpiderTaskStatus, number>
  )

  return [
    {
      label: '总任务数',
      value: tasks.value.length,
      hint: '全部已创建流程任务',
      icon: 'ri:apps-2-line',
      color: '#0f766e',
      bg: 'rgba(15, 118, 110, 0.12)'
    },
    {
      label: '运行中',
      value: counts.running,
      hint: '正在执行的采集任务',
      icon: 'ri:loader-4-line',
      color: '#d97706',
      bg: 'rgba(217, 119, 6, 0.12)'
    },
    {
      label: '已完成',
      value: counts.completed,
      hint: '最近成功跑完的流程',
      icon: 'ri:checkbox-circle-line',
      color: '#16a34a',
      bg: 'rgba(22, 163, 74, 0.12)'
    },
    {
      label: '异常任务',
      value: counts.failed,
      hint: '需要检查流程配置或目标站点',
      icon: 'ri:error-warning-line',
      color: '#dc2626',
      bg: 'rgba(220, 38, 38, 0.12)'
    }
  ]
})

const dateTimeFormatter = new Intl.DateTimeFormat('zh-CN', {
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: false
})

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await fetchSpiderTasks()
  } catch (error) {
    ElMessage.error('任务列表加载失败')
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  try {
    const { value } = await ElMessageBox.prompt('输入任务名称后会直接进入流程编辑器。', '新建采集任务', {
      confirmButtonText: '创建',
      cancelButtonText: '取消',
      inputPlaceholder: '例如：博客列表采集'
    })

    if (!value) return

    const task = await createSpiderTask({
      name: value,
      flow_data: createEmptyFlowData()
    })

    ElMessage.success('任务创建成功')
    router.push(`/spider/editor/${task.id}`)
  } catch {
    // cancel
  }
}

function handleEdit(task: SpiderTask) {
  router.push(`/spider/editor/${task.id}`)
}

async function handleRun(task: SpiderTask) {
  loading.value = true
  try {
    const result = await runSpiderTask(task.id)
    if (result.status === 'completed') {
      ElMessage.success('任务运行完成')
    } else {
      ElMessage.error(result.error || '任务运行失败')
    }
    await loadTasks()
  } catch {
    ElMessage.error('任务运行失败')
  } finally {
    loading.value = false
  }
}

async function handleDelete(task: SpiderTask) {
  try {
    await ElMessageBox.confirm(`确认删除任务「${task.name}」吗？`, '删除任务', {
      type: 'warning'
    })
    await deleteSpiderTask(task.id)
    ElMessage.success('任务已删除')
    await loadTasks()
  } catch {
    // cancel
  }
}

function handleCurrentChange(current: number) {
  pagination.value.current = current
}

function handleSizeChange(size: number) {
  pagination.value.size = size
  pagination.value.current = 1
}

function formatDateTime(value?: string | null) {
  if (!value) return '--'
  const normalized = value.includes('T') ? value : value.replace(' ', 'T')
  const date = new Date(normalized)
  if (Number.isNaN(date.getTime())) return value
  return dateTimeFormatter.format(date)
}

function getScheduleSummary(task: SpiderTask) {
  const config = task.schedule_config || {}
  if (!task.schedule_enabled) return '未启用'
  if (config.type === 'daily') return `每日 ${config.daily_time || '--'}`
  if (config.type === 'cron') return config.cron_expression ? `Cron · ${config.cron_expression}` : 'Cron'
  return `每 ${config.interval_minutes || '--'} 分钟`
}

function validateScheduleForm() {
  if (!scheduleForm.schedule_enabled) return true

  if (scheduleForm.type === 'interval') {
    const minutes = Number(scheduleForm.interval_minutes)
    if (!Number.isFinite(minutes) || minutes <= 0) {
      ElMessage.warning('请填写大于 0 的间隔分钟数')
      return false
    }
  }

  if (scheduleForm.type === 'daily' && !/^([01]\d|2[0-3]):([0-5]\d)$/.test(scheduleForm.daily_time.trim())) {
    ElMessage.warning('每日时间格式应为 HH:mm，例如 09:30')
    return false
  }

  if (scheduleForm.type === 'cron' && !scheduleForm.cron_expression.trim()) {
    ElMessage.warning('请填写 Cron 表达式')
    return false
  }

  return true
}

const columns: ColumnOption<SpiderTask>[] = [
  { type: 'index', label: '序号', width: 70 },
  {
    prop: 'name',
    label: '任务名称',
    minWidth: 220,
    formatter: (row) =>
      h('div', { class: 'task-name-cell' }, [
        h('div', { class: 'task-name-cell__title' }, row.name),
        h('div', { class: 'task-name-cell__meta' }, `${row.flow_data?.nodes?.length || 0} 个节点 · ${row.flow_data?.edges?.length || 0} 条连线`)
      ])
  },
  {
    prop: 'status',
    label: '状态',
    width: 120,
    formatter: (row) => h(ElTag, { type: statusMap[row.status].type }, () => statusMap[row.status].label)
  },
  {
    prop: 'updated_at',
    label: '更新时间',
    minWidth: 180,
    formatter: (row) => formatDateTime(row.updated_at)
  },
  {
    prop: 'recent_run_at',
    label: '最近执行时间',
    minWidth: 180,
    formatter: (row) => formatDateTime(row.recent_run_at)
  },
  {
    prop: 'next_run_time',
    label: '下次执行时间',
    minWidth: 180,
    formatter: (row) => formatDateTime(row.next_run_time)
  },
  {
    prop: 'schedule_enabled',
    label: '定时任务',
    minWidth: 210,
    formatter: (row) =>
      h('div', { class: 'task-schedule-cell' }, [
        h(ElTag, { type: row.schedule_enabled ? 'warning' : 'info' }, () => getScheduleSummary(row)),
        h('div', { class: 'task-schedule-cell__meta' }, row.schedule_enabled ? `下次：${formatDateTime(row.next_run_time)}` : '保存后可由调度器自动执行')
      ])
  },
  {
    prop: 'operation',
    label: '操作',
    width: 280,
    fixed: 'right',
    formatter: (row) =>
      h('div', { class: 'task-actions' }, [
        h(
          ElButton,
          {
            link: true,
            type: 'primary',
            onClick: () => handleEdit(row)
          },
          () => '编辑'
        ),
        h(
          ElButton,
          {
            link: true,
            type: 'success',
            onClick: () => handleRun(row)
          },
          () => '运行'
        ),
        h(
          ElButton,
          {
            link: true,
            type: 'warning',
            onClick: () => openSchedule(row)
          },
          () => '定时'
        ),
        h(
          ElButton,
          {
            link: true,
            type: 'danger',
            onClick: () => handleDelete(row)
          },
          () => '删除'
        )
      ])
  }
]

onMounted(loadTasks)

function openSchedule(task: SpiderTask) {
  activeTaskId.value = task.id
  scheduleForm.schedule_enabled = task.schedule_enabled || false
  scheduleForm.type = task.schedule_config?.type || 'interval'
  scheduleForm.interval_minutes = String(task.schedule_config?.interval_minutes || '30')
  scheduleForm.daily_time = task.schedule_config?.daily_time || '09:30'
  scheduleForm.cron_expression = task.schedule_config?.cron_expression || '0 */2 * * *'
  scheduleDialogVisible.value = true
}

async function saveSchedule() {
  if (!activeTaskId.value) return
  if (!validateScheduleForm()) return

  try {
    await updateSpiderTask(activeTaskId.value, {
      schedule_enabled: scheduleForm.schedule_enabled,
      schedule_config: {
        type: scheduleForm.type,
        interval_minutes: Number(scheduleForm.interval_minutes),
        daily_time: scheduleForm.daily_time.trim(),
        cron_expression: scheduleForm.cron_expression.trim()
      }
    })
    scheduleDialogVisible.value = false
    ElMessage.success('定时任务配置已保存')
    await loadTasks()
  } catch {
    ElMessage.error('定时任务配置保存失败')
  }
}
</script>

<style scoped>
.spider-task-page {
  display: grid;
  grid-template-rows: auto auto minmax(620px, 1fr);
  gap: 12px;
  height: 100%;
  overflow: auto;
  padding-right: 4px;
}

.task-table-card {
  min-height: 0;
}

.spider-hero {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 28px 30px;
  border-radius: 24px;
  background:
    radial-gradient(circle at top left, rgb(14 165 233 / 18%), transparent 30%),
    radial-gradient(circle at bottom right, rgb(16 185 129 / 18%), transparent 24%),
    linear-gradient(135deg, #0f172a, #1e293b 60%, #0b1120);
  color: white;
}

.spider-hero__eyebrow {
  margin: 0 0 8px;
  color: rgb(186 230 253);
  font-size: 12px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
}

.spider-hero__title {
  margin: 0 0 10px;
  font-size: 30px;
  line-height: 1.2;
}

.spider-hero__desc {
  max-width: 720px;
  margin: 0;
  color: rgb(226 232 240);
  line-height: 1.7;
}

.spider-hero__actions {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.spider-overview-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.overview-card__top {
  display: flex;
  align-items: center;
  gap: 10px;
}

.overview-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  font-size: 18px;
}

.overview-card__label {
  color: #64748b;
  font-size: 13px;
}

.overview-card__value {
  margin-top: 18px;
  color: #0f172a;
  font-size: 30px;
  font-weight: 700;
}

.overview-card__hint {
  margin-top: 8px;
  color: #94a3b8;
  font-size: 12px;
}

.task-table-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.task-table-card__header h3 {
  margin: 0;
  color: #0f172a;
  font-size: 18px;
}

.task-table-card__header p {
  margin: 6px 0 0;
  color: #64748b;
  font-size: 13px;
}

.task-search {
  width: 260px;
}

:deep(.task-name-cell__title) {
  color: #0f172a;
  font-weight: 600;
}

:deep(.task-name-cell__meta) {
  margin-top: 4px;
  color: #94a3b8;
  font-size: 12px;
}

:deep(.task-actions) {
  display: inline-flex;
  gap: 4px;
}

:deep(.task-schedule-cell__meta) {
  margin-top: 6px;
  color: #94a3b8;
  font-size: 12px;
  line-height: 1.4;
}

@media (max-width: 1200px) {
  .spider-overview-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .spider-task-page {
    grid-template-rows: auto;
  }

  .spider-hero,
  .task-table-card__header {
    flex-direction: column;
    align-items: flex-start;
  }

  .spider-overview-grid {
    grid-template-columns: 1fr;
  }

  .task-search {
    width: 100%;
  }
}
</style>
