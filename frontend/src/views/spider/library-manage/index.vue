<template>
  <div class="art-full-height spider-library-manage-page">
    <section class="manage-hero">
      <div>
        <p class="manage-hero__eyebrow">Custom Nodes</p>
        <h2 class="manage-hero__title">节点库管理</h2>
        <p class="manage-hero__desc">在这里维护你自己的业务节点。保存后会进入流程设计和节点库预览，可直接用于拖拽编排。</p>
      </div>
      <ElButton type="primary" @click="openCreateDialog">
        <Icon icon="ri:add-large-line" class="mr-1" />
        新建自定义节点
      </ElButton>
    </section>

    <div class="manage-grid">
      <ElCard shadow="never">
        <template #header>
          <div class="manage-card__header">
            <span>能力边界</span>
            <ElTag>插件文件</ElTag>
          </div>
        </template>
        <div class="manage-card__content">
          <div class="manage-chip-list">
            <span v-for="item in capabilityTags" :key="item" class="manage-chip">{{ item }}</span>
          </div>
          <p class="manage-note">当前版本支持两种插件引擎：`JS` 和 `Python`。同时可通过字段规则定义前端展示哪些属性给用户输入。</p>
        </div>
      </ElCard>

      <ElCard shadow="never">
        <template #header>
          <div class="manage-card__header">
            <span>自定义节点列表</span>
            <ElTag type="info">{{ customNodes.length }} 个</ElTag>
          </div>
        </template>

        <div v-if="customNodes.length" class="custom-node-list">
          <div v-for="item in customNodes" :key="item.type" class="custom-node-card">
            <div class="custom-node-card__head">
              <div class="custom-node-card__title-wrap">
                <span class="custom-node-card__icon" :style="{ color: item.color, background: `${item.color}1a` }">
                  <Icon :icon="item.icon" />
                </span>
                <div>
                  <div class="custom-node-card__title">{{ item.label }}</div>
                  <div class="custom-node-card__meta">{{ getCategoryLabel(item.category) }} · {{ item.type }} · 引擎：{{ getEngineLabel(item.engine) }}</div>
                </div>
              </div>
              <div class="custom-node-card__actions">
                <ElButton link type="primary" @click="openEditDialog(item)">编辑</ElButton>
                <ElButton link type="danger" @click="handleDelete(item.type)">删除</ElButton>
              </div>
            </div>
            <p class="custom-node-card__desc">{{ item.description }}</p>
          </div>
        </div>

        <div v-else class="manage-empty">
          <Icon icon="ri:shapes-line" />
          <div>当前还没有自定义节点</div>
          <p>点击右上角“新建自定义节点”后，你定义的节点会自动出现在节点库预览和流程设计页面。</p>
        </div>
      </ElCard>
    </div>

    <ElCard shadow="never">
      <template #header>
        <div class="manage-card__header">
          <span>使用建议</span>
        </div>
      </template>
      <div class="plan-list">
        <div v-for="item in planList" :key="item.title" class="plan-item">
          <strong>{{ item.title }}</strong>
          <p>{{ item.desc }}</p>
        </div>
      </div>
    </ElCard>

    <ElDialog v-model="dialogVisible" :title="editingType ? '编辑自定义节点' : '新建自定义节点'" width="720px">
      <div class="dialog-form-grid">
        <ElForm label-position="top">
          <ElFormItem label="节点名称">
            <ElInput v-model="form.label" placeholder="例如：商品详情采集" />
          </ElFormItem>
          <ElFormItem label="节点类型标识">
            <ElInput v-model="form.type" :disabled="Boolean(editingType)" placeholder="例如：custom_product_detail" />
          </ElFormItem>
          <ElFormItem label="图标 Iconify">
            <ElInput v-model="form.icon" placeholder="例如：ri:shopping-bag-3-line" />
          </ElFormItem>
          <ElFormItem label="颜色">
            <ElInput v-model="form.color" placeholder="例如：#0ea5e9" />
          </ElFormItem>
          <ElFormItem label="分类">
            <ElSelect v-model="form.category">
              <ElOption v-for="item in categoryOptions" :key="item.key" :label="item.label" :value="item.key" />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="插件引擎">
            <ElSelect v-model="form.engine">
              <ElOption v-for="item in engineOptions" :key="item.value" :label="item.label" :value="item.value" />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="描述">
            <ElInput v-model="form.description" type="textarea" :rows="3" placeholder="描述该节点适合什么业务场景" />
          </ElFormItem>
          <ElFormItem label="默认参数(JSON)">
            <ElInput v-model="defaultsText" type="textarea" :rows="8" placeholder='例如 {"url":"","method":"GET"}' />
          </ElFormItem>
          <ElFormItem label="字段规则(JSON)">
            <ElInput v-model="fieldsText" type="textarea" :rows="8" placeholder='例如 [{"key":"keyword","label":"关键词","component":"input","placeholder":"请输入关键词"}]' />
          </ElFormItem>
          <ElFormItem label="插件代码">
            <ElInput
              v-model="codeText"
              type="textarea"
              :rows="12"
              :placeholder="codePlaceholder"
            />
          </ElFormItem>
        </ElForm>
      </div>
      <template #footer>
        <ElButton @click="dialogVisible = false">取消</ElButton>
        <ElButton type="primary" @click="handleSave">保存</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElButton, ElCard, ElDialog, ElForm, ElFormItem, ElInput, ElMessage, ElMessageBox, ElOption, ElSelect, ElTag } from 'element-plus'
import { Icon } from '@iconify/vue'
import type { SpiderNodeMeta } from '@/types/spider'
import { createPluginNode, deletePluginNode, fetchPluginNodes, updatePluginNode } from '@/api/plugins'
import { emitCustomNodeChange } from '../custom-nodes'
import { SPIDER_NODE_CATEGORIES } from '../shared'

defineOptions({ name: 'SpiderLibraryManagePage' })

const capabilityTags = ['节点展示信息', '字段规则', 'JS / Python 引擎', '默认参数', '流程设计集成']
const engineOptions = [
  { label: 'JS 插件', value: 'js' },
  { label: 'Python 插件', value: 'python' }
]
const planList = [
  { title: '命名规范', desc: '推荐使用 `custom_业务含义` 作为类型标识，避免和内置节点重名。' },
  { title: '字段规则', desc: '字段规则决定右侧属性表单如何展示，支持 input、textarea、number、select、switch。' },
  { title: '代码约定', desc: 'JS 插件代码返回 `(params, context) => any`；Python 插件代码需要定义 `run(params, context)` 函数。' }
]

const categoryOptions = SPIDER_NODE_CATEGORIES
const customNodes = ref<SpiderNodeMeta[]>([])
const dialogVisible = ref(false)
const editingType = ref('')
const defaultsText = ref('{}')
const fieldsText = ref('[]')
const codeText = ref('')
const form = reactive<SpiderNodeMeta>({
  type: '',
  label: '',
  icon: 'ri:shapes-line',
  color: '#0ea5e9',
  category: 'custom',
  description: '',
  engine: 'js',
  fields: [],
  code: '',
  defaults: {}
})

const codePlaceholder = computed(() => {
  if (form.engine === 'js') {
    return "例如：\n(params, context) => {\n  return { keyword: params.keyword, title: document.title }\n}"
  }
  if (form.engine === 'python') {
    return "例如：\ndef run(params, context):\n    return {\n        'keyword': params.get('keyword'),\n        'count': len(context)\n    }"
  }
  return '请填写 JS 或 Python 插件代码。'
})

const reservedTypes = computed(() => new Set(['http_request', 'page_crawl', 'data_extract', 'json_parse', 'js_execute', 'if_condition', 'for_each', 'browser_click', 'browser_input', 'browser_wait', 'browser_screenshot', 'data_store', 'log']))

function refreshList() {
  fetchPluginNodes()
    .then((data) => {
      customNodes.value = data
    })
    .catch(() => {
      customNodes.value = []
    })
}

function resetForm() {
  form.type = ''
  form.label = ''
  form.icon = 'ri:shapes-line'
  form.color = '#0ea5e9'
  form.category = 'custom'
  form.description = ''
  form.engine = 'js'
  form.fields = []
  form.code = ''
  form.defaults = {}
  defaultsText.value = '{}'
  fieldsText.value = '[]'
  codeText.value = ''
  editingType.value = ''
}

function openCreateDialog() {
  resetForm()
  dialogVisible.value = true
}

function openEditDialog(node: SpiderNodeMeta) {
  editingType.value = node.type
  form.type = node.type
  form.label = node.label
  form.icon = node.icon
  form.color = node.color
  form.category = node.category
  form.description = node.description
  form.engine = node.engine || 'js'
  form.fields = node.fields || []
  form.code = node.code || ''
  form.defaults = node.defaults
  defaultsText.value = JSON.stringify(node.defaults || {}, null, 2)
  fieldsText.value = JSON.stringify(node.fields || [], null, 2)
  codeText.value = node.code || ''
  dialogVisible.value = true
}

function getCategoryLabel(category: string) {
  return categoryOptions.find((item) => item.key === category)?.label || category
}

function getEngineLabel(engine?: string) {
  return engineOptions.find((item) => item.value === engine)?.label || engine || 'JS 插件'
}

function validateForm() {
  if (!form.label.trim()) return '请填写节点名称'
  if (!form.type.trim()) return '请填写节点类型标识'
  if (!/^[a-z][a-z0-9_]*$/i.test(form.type.trim())) return '节点类型标识只支持字母、数字和下划线，且需以字母开头'
  if (!editingType.value && reservedTypes.value.has(form.type.trim())) return '该类型标识与内置节点冲突，请换一个'
  return ''
}

async function handleSave() {
  const error = validateForm()
  if (error) {
    ElMessage.warning(error)
    return
  }

  try {
    const defaults = JSON.parse(defaultsText.value || '{}')
    const fields = JSON.parse(fieldsText.value || '[]')
    const payload = {
      type: form.type.trim(),
      label: form.label.trim(),
      icon: form.icon.trim() || 'ri:shapes-line',
      color: form.color.trim() || '#0ea5e9',
      category: form.category,
      description: form.description.trim(),
      engine: form.engine || 'js',
      fields,
      code: codeText.value,
      defaults
    }
    if (editingType.value) {
      await updatePluginNode(editingType.value, payload)
    } else {
      await createPluginNode(payload)
    }
    dialogVisible.value = false
    emitCustomNodeChange()
    refreshList()
    ElMessage.success('自定义节点已保存')
  } catch (error) {
    ElMessage.error(error instanceof SyntaxError ? '默认参数或字段规则 JSON 格式不正确' : '保存插件节点失败')
  }
}

async function handleDelete(type: string) {
  try {
    await ElMessageBox.confirm('确认删除这个自定义节点吗？删除后流程设计里也会移除它。', '删除节点', { type: 'warning' })
    await deletePluginNode(type)
    emitCustomNodeChange()
    refreshList()
    ElMessage.success('自定义节点已删除')
  } catch {
    // cancel
  }
}

onMounted(() => {
  refreshList()
})
</script>

<style scoped>
.spider-library-manage-page {
  display: grid;
  gap: 12px;
  height: 100%;
  overflow: auto;
}

.manage-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
  padding: 24px 28px;
  border-radius: 24px;
  background: linear-gradient(135deg, #f0fdf4, #ffffff 42%, #eff6ff);
  border: 1px solid rgb(148 163 184 / 16%);
}

.manage-hero__eyebrow {
  margin: 0 0 8px;
  color: #15803d;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.manage-hero__title {
  margin: 0;
  color: #0f172a;
  font-size: 28px;
}

.manage-hero__desc {
  margin: 10px 0 0;
  max-width: 760px;
  color: #64748b;
  line-height: 1.7;
}

.manage-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.manage-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.manage-card__content {
  display: grid;
  gap: 12px;
}

.manage-chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.manage-chip {
  padding: 8px 12px;
  border-radius: 999px;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 12px;
  font-weight: 600;
}

.manage-note,
.plan-item p,
.manage-empty p,
.custom-node-card__desc {
  margin: 0;
  color: #64748b;
  font-size: 13px;
  line-height: 1.7;
}

.manage-empty {
  display: grid;
  place-items: center;
  gap: 8px;
  min-height: 220px;
  text-align: center;
}

.manage-empty .iconify {
  font-size: 28px;
  color: #94a3b8;
}

.custom-node-list,
.plan-list {
  display: grid;
  gap: 12px;
}

.custom-node-card,
.plan-item {
  padding: 14px 16px;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #fff;
}

.custom-node-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.custom-node-card__title-wrap {
  display: flex;
  gap: 10px;
}

.custom-node-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 12px;
  font-size: 18px;
}

.custom-node-card__title,
.plan-item strong {
  color: #0f172a;
  font-size: 14px;
  font-weight: 700;
}

.custom-node-card__meta {
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
}

.custom-node-card__actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.custom-node-card__desc {
  margin-top: 10px;
}

.dialog-form-grid {
  max-height: 65vh;
  overflow: auto;
}

@media (max-width: 1100px) {
  .manage-hero,
  .manage-grid {
    grid-template-columns: 1fr;
    display: grid;
  }
}
</style>
