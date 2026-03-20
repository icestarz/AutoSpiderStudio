<template>
  <div class="spider-editor-page art-full-height">
    <section class="editor-topbar">
      <div class="editor-topbar__main">
        <div>
          <p class="editor-topbar__eyebrow">Flow Builder</p>
          <div class="editor-topbar__title-row editor-topbar__fields-row">
            <ElInput v-model="form.name" placeholder="输入任务名称" class="editor-name-input" />
            <ElInput
              v-model="form.description"
              placeholder="描述这个流程要做什么，比如抓取商品列表并提取价格。"
              class="editor-desc-input"
            />
            <ElTag v-if="taskId" type="info">任务 #{{ taskId }}</ElTag>
          </div>
        </div>

        <div class="editor-topbar__actions">
          <ElButton @click="goBack">
            <Icon icon="ri:arrow-left-line" class="mr-1" />
            返回列表
          </ElButton>
          <ElButton @click="resetCanvas">
            <Icon icon="ri:eraser-line" class="mr-1" />
            清空画布
          </ElButton>
          <ElButton :disabled="!selectedEdgeId" @click="removeSelectedEdge">
            <Icon icon="ri:delete-bin-line" class="mr-1" />
            删除连线
          </ElButton>
          <ElButton type="primary" :loading="saving" @click="handleSaveClick">
            <Icon icon="ri:save-line" class="mr-1" />
            保存流程
          </ElButton>
          <ElButton type="success" :loading="running" @click="runFlow">
            <Icon icon="ri:play-circle-line" class="mr-1" />
            运行任务
          </ElButton>
        </div>
      </div>
    </section>

    <section class="editor-body">
      <aside class="editor-panel editor-panel--left">
        <div class="panel-section">
          <div class="panel-section__title">节点库</div>
          <div class="palette-group-list">
            <div v-for="group in groupedNodeList" :key="group.key" class="palette-group">
              <button class="palette-group__header" type="button" @click="toggleGroup(group.key)">
                <span class="palette-group__icon">
                  <Icon :icon="group.icon" />
                </span>
                <div>
                  <div class="palette-group__title">{{ group.label }}</div>
                  <div class="palette-group__desc">{{ group.description }}</div>
                </div>
                <span class="palette-group__arrow">
                  <Icon :icon="collapsedGroups[group.key] ? 'ri:arrow-right-s-line' : 'ri:arrow-down-s-line'" />
                </span>
              </button>

              <div v-show="!collapsedGroups[group.key]" class="palette-grid">
                <button
                  v-for="item in group.items"
                  :key="item.type"
                  class="palette-card"
                  :class="{ 'palette-card--active': activePaletteType === item.type }"
                  type="button"
                  @click.stop="selectPaletteNode(item.type)"
                  @dblclick.stop.prevent="handlePaletteDoubleClick(item.type)"
                >
                  <span class="palette-card__icon" :style="{ color: item.color, background: `${item.color}1a` }">
                    <Icon :icon="item.icon" />
                  </span>
                  <span class="palette-card__body">
                    <strong>{{ item.label }}</strong>
                    <small>{{ item.description }}</small>
                  </span>
                  <span class="palette-card__action" @click.stop.prevent="safeAddNode(item.type)">
                    <Icon icon="ri:add-line" />
                  </span>
                </button>
              </div>
            </div>
          </div>
        </div>

        <div class="panel-section">
          <div class="panel-section__title">流程概览</div>
          <div class="overview-list">
            <div class="overview-list__item">
              <span>节点数</span>
              <strong>{{ nodes.length }}</strong>
            </div>
            <div class="overview-list__item">
              <span>连线数</span>
              <strong>{{ edges.length }}</strong>
            </div>
            <div class="overview-list__item">
              <span>根节点</span>
              <strong>{{ rootNodeCount }}</strong>
            </div>
          </div>
        </div>
      </aside>

      <main class="editor-canvas-wrap">
        <div class="editor-canvas-header">
          <div>
            <h3>流程画布</h3>
            <p>拖拽节点位置，右侧配置参数，节点之间连线后按拓扑顺序执行；选中连线后可按 Delete 或 Backspace 快速删除。</p>
          </div>
          <ElButton text @click="fitViewSafe">
            <Icon icon="ri:focus-3-line" class="mr-1" />
            自适应视图
          </ElButton>
        </div>

        <div class="editor-canvas">
          <VueFlow
            v-model:nodes="nodes"
            v-model:edges="edges"
            :node-types="nodeTypes"
            :default-viewport="{ zoom: 0.8, x: 20, y: 10 }"
            :edges-focusable="true"
            class="spider-flow"
            fit-view-on-init
            @connect="handleConnect"
            @node-click="handleNodeClick"
            @edge-click="handleEdgeClick"
            @pane-click="selectedNodeId = ''; clearSelectedEdge()"
          >
            <Background pattern-color="#cbd5e1" :gap="20" :size="1.1" />
            <MiniMap pannable zoomable />
            <Controls />
          </VueFlow>
        </div>
      </main>

      <aside class="editor-panel editor-panel--right">
        <div class="panel-section">
          <div class="panel-section__title">节点配置</div>

          <template v-if="selectedNode">
            <div class="selected-node-card" :style="{ '--accent': selectedMeta?.color || '#409eff' }">
              <div class="selected-node-card__icon">
                <Icon :icon="selectedMeta?.icon || 'ri:node-tree'" />
              </div>
              <div>
                <div class="selected-node-card__title">{{ selectedMeta?.label || selectedNode.type }}</div>
                <div class="selected-node-card__desc">{{ selectedMeta?.description }}</div>
              </div>
            </div>

            <div class="config-form">
              <template v-for="field in configFields" :key="field.key">
                <label class="config-form__label">
                  <span>{{ field.label }}</span>
                  <ElTooltip v-if="field.help" :content="field.help" placement="top">
                    <span class="config-form__help">?</span>
                  </ElTooltip>
                </label>

                <div v-if="field.component === 'input'" class="config-form__control-row">
                  <ElInput
                    v-model="fieldModel[field.key]"
                    :placeholder="field.placeholder"
                  />
                  <ElButton v-if="allowFieldReference(field)" @click="openReferenceDialog(field.key)">引用</ElButton>
                </div>

                <div v-else-if="field.component === 'textarea'" class="config-form__control-row config-form__control-row--top">
                  <ElInput
                    v-model="fieldModel[field.key]"
                    type="textarea"
                    :rows="field.rows || 4"
                    :placeholder="field.placeholder"
                  />
                  <ElButton v-if="allowFieldReference(field)" @click="openReferenceDialog(field.key)">引用</ElButton>
                </div>

                <ElInputNumber
                  v-else-if="field.component === 'number'"
                  v-model="fieldModel[field.key]"
                  :min="field.min ?? 0"
                  :max="field.max ?? 999999"
                  class="config-form__number"
                />

                <ElSwitch v-else-if="field.component === 'switch'" v-model="fieldModel[field.key]" />

                <ElSelect v-else-if="field.component === 'select'" v-model="fieldModel[field.key]" :multiple="Boolean(field.multiple)">
                  <ElOption
                    v-for="option in getFieldOptions(field)"
                    :key="String(option.value)"
                    :label="option.label"
                    :value="option.value"
                  />
                </ElSelect>
              </template>

              <template v-if="selectedNode.type === 'data_extract'">
                <div class="config-form__block-header">
                  <span>提取规则</span>
                  <ElButton text @click="addSelector">新增规则</ElButton>
                </div>
                <div
                  v-for="(selector, index) in selectorList"
                  :key="`${selectedNode.id}-${index}`"
                  class="selector-card"
                >
                  <ElInput v-model="selector.name" placeholder="字段名，例如 title" />
                  <ElInput v-model="selector.expr" placeholder="CSS 或 XPath 表达式" />
                  <ElSelect v-model="selector.type">
                    <ElOption label="CSS" value="css" />
                    <ElOption label="XPath" value="xpath" />
                  </ElSelect>
                  <ElButton text type="danger" @click="removeSelector(index)">删除</ElButton>
                </div>
              </template>

              <template v-if="selectedNode.type === 'data_store' && (fieldModel.storageType === 'excel' || fieldModel.storageType === 'database')">
                <div class="config-form__block-header">
                  <span>字段映射</span>
                  <div>
                    <ElButton text @click="autoGenerateStoreMappings">自动生成</ElButton>
                    <ElButton text @click="addStoreMapping">新增映射</ElButton>
                  </div>
                </div>
                <div v-for="(mapping, index) in selectedStoreMappings" :key="`${selectedNode.id}-mapping-${index}`" class="selector-card">
                  <div class="config-form__control-row">
                    <ElInput :model-value="mapping.sourceKey" placeholder="请选择上游字段" readonly />
                    <ElButton @click="openMappingDialog(index)">选择字段</ElButton>
                  </div>
                  <ElInput v-model="mapping.columnName" placeholder="列名或数据库字段名，例如 标题 / price" />
                  <ElButton text type="danger" @click="removeStoreMapping(index)">删除</ElButton>
                </div>
              </template>

              <template v-if="selectedNode.type === 'data_store' && fieldModel.storageType === 'database'">
                <div class="config-form__footer">
                  <ElButton :loading="testingDatabase" @click="handleTestDatabase">测试数据库连接</ElButton>
                </div>
              </template>

              <template v-if="jsonFieldKeys.length">
                <label class="config-form__label">JSON 参数</label>
                <ElInput
                  v-model="jsonText"
                  type="textarea"
                  :rows="6"
                  placeholder='例如 {"User-Agent":"AutoSpider"}'
                  @blur="applyJsonFields"
                />
                <div class="config-form__hint">离开输入框时会自动尝试解析为 JSON。</div>
              </template>

              <div class="config-form__footer">
                <ElButton type="danger" plain @click="removeCurrentNode">删除当前节点</ElButton>
              </div>
            </div>
          </template>

          <template v-else-if="activePaletteMeta">
            <div class="selected-node-card" :style="{ '--accent': activePaletteMeta.color || '#409eff' }">
              <div class="selected-node-card__icon">
                <Icon :icon="activePaletteMeta.icon || 'ri:node-tree'" />
              </div>
              <div>
                <div class="selected-node-card__title">{{ activePaletteMeta.label }}</div>
                <div class="selected-node-card__desc">{{ activePaletteMeta.description }}</div>
              </div>
            </div>

            <div class="config-form">
              <div class="config-form__block-header">
                <span>节点属性预览</span>
                <ElButton type="primary" size="small" @click="safeAddNode(activePaletteMeta.type)">添加到画布</ElButton>
              </div>
              <template v-for="field in activePaletteConfigFields" :key="field.key">
                <label class="config-form__label">
                  <span>{{ field.label }}</span>
                  <ElTooltip v-if="field.help" :content="field.help" placement="top">
                    <span class="config-form__help">?</span>
                  </ElTooltip>
                </label>

                <div v-if="field.component === 'input'" class="config-form__control-row">
                  <ElInput
                    :model-value="getPreviewValue(field.key)"
                    :placeholder="field.placeholder"
                    disabled
                  />
                  <ElButton disabled>引用</ElButton>
                </div>

                <div v-else-if="field.component === 'textarea'" class="config-form__control-row config-form__control-row--top">
                  <ElInput
                    :model-value="getPreviewValue(field.key)"
                    type="textarea"
                    :rows="field.rows || 4"
                    :placeholder="field.placeholder"
                    disabled
                  />
                  <ElButton disabled>引用</ElButton>
                </div>

                <ElInputNumber
                  v-else-if="field.component === 'number'"
                  :model-value="Number(getPreviewValue(field.key) || 0)"
                  class="config-form__number"
                  disabled
                />

                <ElSwitch v-else-if="field.component === 'switch'" :model-value="Boolean(getPreviewValue(field.key))" disabled />

                <ElSelect v-else-if="field.component === 'select'" :model-value="getPreviewValue(field.key)" :multiple="Boolean(field.multiple)" disabled>
                  <ElOption
                    v-for="option in getFieldOptions(field)"
                    :key="String(option.value)"
                    :label="option.label"
                    :value="option.value"
                  />
                </ElSelect>
              </template>

              <template v-if="activePaletteType === 'data_extract'">
                <div class="config-form__block-header">
                  <span>提取规则</span>
                  <ElButton text disabled>新增规则</ElButton>
                </div>
                <div v-for="(selector, index) in activePreviewSelectors" :key="index" class="selector-card selector-card--disabled">
                  <ElInput :model-value="selector.name" disabled />
                  <ElInput :model-value="selector.expr" disabled />
                  <ElSelect :model-value="selector.type" disabled>
                    <ElOption label="CSS" value="css" />
                    <ElOption label="XPath" value="xpath" />
                  </ElSelect>
                </div>
              </template>

              <template v-if="activePaletteType === 'data_store' && ((activePaletteMeta.defaults || {}).storageType === 'excel' || (activePaletteMeta.defaults || {}).storageType === 'database')">
                <div class="config-form__block-header">
                  <span>字段映射</span>
                  <ElButton text disabled>新增映射</ElButton>
                </div>
                <div v-for="(mapping, index) in previewStoreMappings" :key="index" class="selector-card selector-card--disabled">
                  <ElInput :model-value="mapping.sourceKey" disabled />
                  <ElInput :model-value="mapping.columnName" disabled />
                  <ElButton text disabled>删除</ElButton>
                </div>
              </template>

              <template v-if="activePaletteJsonFieldKeys.length">
                <label class="config-form__label">JSON 参数</label>
                <ElInput
                  :model-value="activePaletteJsonText"
                  type="textarea"
                  :rows="6"
                  disabled
                />
                <div class="config-form__hint">离开输入框时会自动尝试解析为 JSON。</div>
              </template>

              <div class="config-form__hint">单击节点库只预览属性；双击左侧节点卡片，或点右上角按钮，都可以加入流程画布。</div>
            </div>
          </template>

          <div v-else class="empty-config-state">
            <Icon icon="ri:cursor-line" />
            <span>点击画布中的节点后在这里配置参数，或单击左侧节点查看属性。</span>
          </div>
        </div>
      </aside>
    </section>

    <ElDrawer v-model="resultVisible" title="执行结果" size="42%">
      <div class="result-panel">
        <ElAlert
          v-if="executionResult?.error"
          type="error"
          :title="executionResult.error || '执行失败'"
          :closable="false"
        />

        <div class="result-block">
          <div class="result-block__title">执行日志</div>
          <div class="result-log-list">
            <div v-for="(item, index) in executionResult?.logs || []" :key="index" class="result-log-item">
              <ElTag :type="item.status === 'success' ? 'success' : item.status === 'running' ? 'warning' : 'danger'">
                {{ getNodeTypeLabel(item.node_type) }}
              </ElTag>
              <span>{{ item.message || getStatusLabel(item.status) }}</span>
            </div>
          </div>
        </div>

        <div class="result-block">
          <div class="result-block__title">节点结果</div>
          <div v-if="nodeResultCards.length" class="result-node-list">
            <div v-for="item in nodeResultCards" :key="item.nodeId" class="result-node-card">
              <div class="result-node-card__head">
                <div>
                  <div class="result-node-card__title">{{ item.label }}</div>
                  <div class="result-node-card__meta">{{ item.nodeType }} · {{ item.nodeId }}</div>
                </div>
                <ElTag type="success">{{ getStatusLabel(item.status) }}</ElTag>
              </div>
              <div class="result-node-card__summary">{{ item.summary }}</div>
              <div v-if="item.pageResults.length" class="result-page-list">
                <div v-for="page in item.pageResults" :key="page.page" class="result-page-item">
                  <div class="result-page-item__meta">
                    <span>第 {{ page.page }} 页</span>
                    <strong>{{ page.count }} 条</strong>
                  </div>
                  <img
                    v-if="page.screenshot"
                    :src="page.screenshot"
                    alt="分页截图"
                    class="result-page-item__image"
                    @click="openScreenshotPreview(page.screenshot)"
                  />
                </div>
              </div>
              <img
                v-if="item.screenshot"
                :src="item.screenshot"
                alt="节点截图"
                class="result-node-card__image"
                @click="openScreenshotPreview(item.screenshot)"
              />
              <div v-if="item.hasLargeRaw" class="result-node-card__actions">
                <ElButton size="small" @click="toggleRawExpand(item.nodeId)">
                  {{ expandedRawNodeIds[item.nodeId] ? '收起详情' : '查看详情' }}
                </ElButton>
              </div>
              <pre class="result-node-card__json">{{ item.resultText }}</pre>
            </div>
          </div>
          <div v-else class="result-empty">当前没有可展示的节点返回结果</div>
        </div>

        <div class="result-block">
          <div class="result-block__title">返回数据</div>
          <pre class="result-json">{{ prettyResult }}</pre>
        </div>
      </div>
    </ElDrawer>

    <ElDialog v-model="referenceDialogVisible" title="选择节点数据引用" width="680px">
      <div class="reference-dialog">
        <div class="reference-grid">
          <div>
            <div class="config-form__label">来源</div>
            <ElSelect v-model="referenceForm.sourceType" class="w-full">
              <ElOption label="默认上级节点" value="prev" />
              <ElOption label="指定节点" value="node" />
              <ElOption label="全局变量" value="global" />
            </ElSelect>
          </div>

          <div v-if="referenceForm.sourceType === 'node'">
            <div class="config-form__label">来源节点</div>
            <ElSelect v-model="referenceForm.nodeId" class="w-full">
              <ElOption v-for="item in referenceNodeOptions" :key="item.value" :label="item.label" :value="item.value" />
            </ElSelect>
          </div>

          <div v-if="referenceForm.sourceType === 'global'">
            <div class="config-form__label">全局变量</div>
            <ElSelect v-model="referenceForm.path" class="w-full">
              <ElOption label="current_page" value="current_page" />
              <ElOption label="pagination.current_page" value="pagination.current_page" />
              <ElOption label="pagination.max_pages" value="pagination.max_pages" />
              <ElOption label="pagination.loop_count" value="pagination.loop_count" />
            </ElSelect>
          </div>

          <div v-if="referenceForm.sourceType !== 'global'">
            <div class="config-form__label">结果域</div>
            <ElSelect v-model="referenceForm.scope" class="w-full">
              <ElOption v-for="item in referenceScopeOptions" :key="item.value" :label="item.label" :value="item.value" />
            </ElSelect>
          </div>

          <div v-if="referenceForm.sourceType !== 'global'">
            <div class="config-form__label">字段路径</div>
            <ElInput v-model="referenceForm.path" placeholder="例如 title / body / items.0.name" />
          </div>
        </div>

        <div class="config-form__hint">留空时默认取上级节点；选择具体节点后，会自动生成精确表达式。</div>
        <pre class="result-json">{{ referenceExpression }}</pre>
      </div>
      <template #footer>
        <ElButton @click="referenceDialogVisible = false">取消</ElButton>
        <ElButton type="primary" @click="applyReferenceExpression">插入表达式</ElButton>
      </template>
    </ElDialog>

    <ElDialog v-model="mappingDialogVisible" title="选择字段映射来源" width="680px">
      <div class="reference-dialog">
        <div class="reference-grid">
          <div>
            <div class="config-form__label">来源节点</div>
            <ElSelect v-model="mappingForm.nodeId" class="w-full">
              <ElOption v-for="item in referenceNodeOptions" :key="item.value" :label="item.label" :value="item.value" />
            </ElSelect>
          </div>
          <div>
            <div class="config-form__label">结果域</div>
            <ElSelect v-model="mappingForm.scope" class="w-full">
              <ElOption v-for="item in mappingScopeOptions" :key="item.value" :label="item.label" :value="item.value" />
            </ElSelect>
          </div>
          <div>
            <div class="config-form__label">字段</div>
            <div class="mapping-tree-wrap">
              <ElTree
                v-if="mappingFieldTree.length"
                :data="mappingFieldTree"
                node-key="value"
                default-expand-all
                :expand-on-click-node="false"
                @node-click="handleMappingTreeClick"
              >
                <template #default="{ data }">
                  <span class="mapping-tree-node" :class="{ 'mapping-tree-node--leaf': data.isLeaf, 'mapping-tree-node--active': mappingForm.path === data.value }">
                    {{ data.label }}
                  </span>
                </template>
              </ElTree>
              <div v-else class="result-empty">当前没有可选择的字段，请先运行一次上游节点。</div>
            </div>
          </div>
        </div>
        <div class="config-form__hint">字段列表来自最近一次执行结果；如果为空，请先运行一次上游节点。</div>
        <pre class="result-json">{{ mappingExpression }}</pre>
      </div>
      <template #footer>
        <ElButton @click="mappingDialogVisible = false">取消</ElButton>
        <ElButton type="primary" @click="applyMappingExpression">使用该字段</ElButton>
      </template>
    </ElDialog>

    <ElDialog v-model="screenshotPreviewVisible" title="截图预览" width="900px">
      <div class="screenshot-preview-wrap">
        <img v-if="activeScreenshot" :src="activeScreenshot" alt="截图预览" class="screenshot-preview-image" />
      </div>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { addEdge, Position, VueFlow, useVueFlow, type Connection, type Edge, type Node, type XYPosition } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { MiniMap } from '@vue-flow/minimap'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'
import { Icon } from '@iconify/vue'
import {
  ElAlert,
  ElButton,
  ElDialog,
  ElDrawer,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTree,
  ElTooltip,
  ElTag
} from 'element-plus'
import { v4 as uuidv4 } from 'uuid'
import type { ExecutionLog, ExecutionResult, NodeExecutionState, NodeResult, SpiderNodeField, SpiderTask } from '@/types/spider'
import { fetchPluginNodes, testPluginDatabase } from '@/api/plugins'
import { createEmptyFlowData, createSpiderTask, fetchSpiderTask, runSpiderTask, updateSpiderTask } from '@/api/spider'
import FlowNodeCard from '../components/FlowNodeCard.vue'
import { CUSTOM_NODE_EVENT } from '../custom-nodes'
import { getAllSpiderNodeGroups, getAllSpiderNodeList, getAllSpiderNodeMap } from '../shared'

defineOptions({ name: 'SpiderEditorPage' })

type ConfigField = SpiderNodeField

const route = useRoute()
const router = useRouter()

const form = reactive({
  name: '',
  description: ''
})

const taskId = ref<number | null>(null)
const nodes = ref<Node[]>([])
const edges = ref<Edge[]>([])
const saving = ref(false)
const running = ref(false)
const resultVisible = ref(false)
const executionResult = ref<ExecutionResult | null>(null)
const selectedNodeId = ref('')
const selectedEdgeId = ref('')
const jsonText = ref('')
const activePaletteType = ref('')
const referenceDialogVisible = ref(false)
const referenceTargetKey = ref('')
const mappingDialogVisible = ref(false)
const activeMappingIndex = ref(-1)
const screenshotPreviewVisible = ref(false)
const activeScreenshot = ref('')
const expandedRawNodeIds = reactive<Record<string, boolean>>({})
const testingDatabase = ref(false)
const referenceForm = reactive({
  sourceType: 'prev',
  nodeId: '',
  scope: 'result.data',
  path: ''
})
const mappingForm = reactive({
  nodeId: '',
  scope: 'result.data',
  path: ''
})
const pluginNodes = ref<any[]>([])
const nodeLibraryList = ref(getAllSpiderNodeList(pluginNodes.value))
const groupedNodeList = ref(getAllSpiderNodeGroups(pluginNodes.value))

const nodeTypes = computed(() => Object.fromEntries(nodeLibraryList.value.map((item) => [item.type, FlowNodeCard])) as any)
const { fitView } = useVueFlow()
const collapsedGroups = reactive<Record<string, boolean>>({})

syncCollapsedGroups()

const selectedNode = computed(() => nodes.value.find((item) => item.id === selectedNodeId.value) || null)
const selectedMeta = computed(() => {
  const nodeMap = getAllSpiderNodeMap(pluginNodes.value)
  return selectedNode.value ? nodeMap[String(selectedNode.value.type || '')] : null
})
const activePaletteMeta = computed(() => {
  const nodeMap = getAllSpiderNodeMap(pluginNodes.value)
  return activePaletteType.value ? nodeMap[activePaletteType.value] : null
})
const activePaletteConfigFields = computed<ConfigField[]>(() => {
  if (!activePaletteType.value) return []
  const meta = getAllSpiderNodeMap(pluginNodes.value)[String(activePaletteType.value)]
  if (Array.isArray(meta?.fields) && meta.fields.length) return meta.fields
  if (String(activePaletteType.value) === 'data_store') return getDataStoreFields((meta?.defaults || {}) as Record<string, any>)
  const configType = String(activePaletteType.value)
  return configFieldMap[configType] || []
})
const activePreviewSelectors = computed<Array<{ name: string; expr: string; type: string }>>(() => {
  const defaults = activePaletteMeta.value?.defaults as Record<string, any> | undefined
  return defaults?.selectors || []
})
const activePaletteJsonFieldKeys = computed(() => {
  if (!activePaletteType.value) return []
  if (activePaletteType.value === 'http_request') return ['headers']
  return []
})
const activePaletteJsonText = computed(() => {
  if (!activePaletteJsonFieldKeys.value.length) return ''
  const defaults = (activePaletteMeta.value?.defaults || {}) as Record<string, unknown>
  return JSON.stringify(Object.fromEntries(activePaletteJsonFieldKeys.value.map((key) => [key, defaults[key] ?? {}])), null, 2)
})

const rootNodeCount = computed(() => {
  const targets = new Set(edges.value.map((item) => item.target))
  return nodes.value.filter((item) => !targets.has(item.id)).length
})

const referenceScopeOptions = [
  { label: 'result.data', value: 'result.data' },
  { label: 'result.raw', value: 'result.raw' },
  { label: 'status', value: 'status' },
  { label: 'result.error', value: 'result.error' },
  { label: 'result.metrics', value: 'result.metrics' }
]

const referenceNodeOptions = computed(() =>
  nodes.value
    .filter((item) => item.id !== selectedNode.value?.id)
    .map((item) => ({
      value: item.id,
      label: `${String(item.data?.label || item.type)} · ${item.id}`
    }))
)

const referenceExpression = computed(() => {
  const scope = referenceForm.scope
  const path = referenceForm.path.trim()
  const suffix = path ? `.${path}` : ''
  if (referenceForm.sourceType === 'prev') {
    return `{{ inputs.prev.${scope}${suffix} }}`
  }
  if (referenceForm.sourceType === 'global') {
    return `{{ globals.${referenceForm.path} }}`
  }
  if (!referenceForm.nodeId) {
    return '{{ nodes.node_id.result.data }}'
  }
  return `{{ nodes.${referenceForm.nodeId}.${scope}${suffix} }}`
})

const mappingScopeOptions = [
  { label: 'result.data', value: 'result.data' },
  { label: 'result.raw', value: 'result.raw' }
]

const mappingPathOptions = computed(() => {
  if (!mappingForm.nodeId || !executionResult.value?.context?.nodes?.[mappingForm.nodeId]?.result) return []
  const state = executionResult.value.context.nodes[mappingForm.nodeId]
  const source = mappingForm.scope === 'result.raw' ? state.result?.raw : state.result?.data
  return flattenObjectPaths(source).map((item) => ({ label: item, value: item }))
})

const mappingFieldTree = computed(() => {
  if (!mappingForm.nodeId || !executionResult.value?.context?.nodes?.[mappingForm.nodeId]?.result) return []
  const state = executionResult.value.context.nodes[mappingForm.nodeId]
  const source = mappingForm.scope === 'result.raw' ? state.result?.raw : state.result?.data
  return buildFieldTree(source)
})

const mappingExpression = computed(() => {
  if (!mappingForm.nodeId || !mappingForm.path) return '{{ nodes.node_id.result.data.field }}'
  return `{{ nodes.${mappingForm.nodeId}.${mappingForm.scope}.${mappingForm.path} }}`
})

const fieldModel = computed<Record<string, any>>({
  get() {
    return (selectedNode.value?.data || {}) as Record<string, any>
  },
  set(value) {
    if (!selectedNode.value) return
    updateNodeData(selectedNode.value.id, value)
  }
})

const selectorList = computed<Array<{ name: string; expr: string; type: string }>>({
  get() {
    return (fieldModel.value.selectors as Array<{ name: string; expr: string; type: string }>) || []
  },
  set(value) {
    fieldModel.value = {
      ...fieldModel.value,
      selectors: value
    }
  }
})

const configFieldMap: Record<string, ConfigField[]> = {
  http_request: [
      { key: 'url', label: '请求地址', component: 'input', fieldType: 'value', help: '填写要请求的完整 URL，也可以通过引用按钮使用上游节点生成的地址。', placeholder: 'https://example.com/api/list' },
      {
        key: 'method',
        label: '请求方法',
        component: 'select',
        fieldType: 'config',
        options: ['GET', 'POST', 'PUT', 'DELETE'].map((value) => ({ label: value, value }))
      },
      { key: 'body', label: '请求体', component: 'textarea', fieldType: 'value', help: '用于 POST/PUT 等请求的正文内容，支持填写 JSON 或引用上游节点结果。', rows: 5, placeholder: '支持引用上游节点数据' }
    ],
  page_crawl: [
      { key: 'url', label: '页面地址', component: 'input', fieldType: 'value', help: '浏览器将打开这个页面地址，适合抓取需要渲染的动态页面。', placeholder: 'https://example.com' },
      { key: 'waitSelector', label: '等待选择器', component: 'input', fieldType: 'selector', help: '填写 CSS 选择器，页面出现该元素后再继续执行。', placeholder: '.list .item' },
      { key: 'waitTime', label: '等待秒数', component: 'number', fieldType: 'config', min: 0, max: 60 },
      { key: 'showBrowser', label: '显示浏览器窗口', component: 'switch', fieldType: 'config' },
      { key: 'slowMo', label: '慢动作(ms)', component: 'number', fieldType: 'config', min: 0, max: 3000 },
      {
        key: 'waitForLoad',
        label: '页面加载策略',
        component: 'select',
        fieldType: 'config',
        options: ['networkidle', 'load', 'domcontentloaded'].map((value) => ({ label: value, value }))
      }
    ],
  data_extract: [],
  json_parse: [
      { key: 'source', label: '来源字段', component: 'input', fieldType: 'value', help: '填写 JSON 文本来源，可直接写表达式引用上游节点的 result.data 或 result.raw。', placeholder: '支持引用表达式或上游文本' },
      { key: 'jsonString', label: '备用 JSON 字符串', component: 'textarea', fieldType: 'value', rows: 5 }
    ],
  js_execute: [{ key: 'code', label: '执行代码', component: 'textarea', fieldType: 'value', help: '在当前页面上下文执行 JavaScript，可访问 document、window 等浏览器对象。', rows: 8, placeholder: '() => document.title' }],
  if_condition: [{ key: 'condition', label: '表达式', component: 'textarea', fieldType: 'value', help: '返回 true/false 控制流程走向，推荐基于 nodes.xxx.result.data.xxx 判断。', rows: 4, placeholder: '例如 nodes.xxx.result.data.xxx' }],
  for_each: [
      { key: 'items', label: '遍历目标', component: 'input', fieldType: 'value', help: '填写一个数组来源，通常引用上游节点返回的列表数据。', placeholder: '支持引用上游列表数据' },
      { key: 'varName', label: '循环变量名', component: 'input', fieldType: 'config', placeholder: 'item' }
    ],
  pagination_loop: [
      { key: 'nextSelector', label: '下一页选择器', component: 'input', fieldType: 'selector', help: '填写下一页按钮的 CSS 选择器。', placeholder: '.pagination-next' },
      { key: 'disabledNextSelector', label: '禁用态选择器', component: 'input', fieldType: 'selector', help: '用于识别“下一页不可点击”的状态，可留空。', placeholder: '.pagination-next.disabled' },
      { key: 'maxPages', label: '最大页数', component: 'number', fieldType: 'config', help: '防止无限翻页，达到该页数后自动停止。', min: 1, max: 999 },
      { key: 'startPage', label: '起始页码', component: 'number', fieldType: 'config', help: '从第几页开始计数，通常为 1。', min: 1, max: 999 },
      { key: 'stopWhenMissing', label: '无下一页时停止', component: 'switch', fieldType: 'config' },
      { key: 'stopWhenDisabled', label: '下一页禁用时停止', component: 'switch', fieldType: 'config' },
      {
        key: 'waitType',
        label: '翻页等待类型',
        component: 'select',
        fieldType: 'config',
        options: [
          { label: 'selector', value: 'selector' },
          { label: 'navigation', value: 'navigation' },
          { label: 'timeout', value: 'timeout' }
        ]
      },
      { key: 'waitValue', label: '等待值', component: 'input', fieldType: 'selector', help: '翻页后等待的 CSS 选择器或毫秒数。', placeholder: '.list-item / 1000' },
      { key: 'waitTimeout', label: '等待超时(ms)', component: 'number', fieldType: 'config', min: 0, max: 60000 },
      { key: 'stopCondition', label: '停止条件表达式', component: 'textarea', fieldType: 'value', help: '返回 true 时提前结束分页循环，例如 globals.current_page >= 5。', rows: 3, placeholder: '例如 globals.current_page >= 5' },
      { key: 'captureEachPage', label: '每页截图', component: 'switch', fieldType: 'config', help: '开启后会在每一页采集时额外保存一张调试缩略图。' },
      {
        key: 'captureTiming',
        label: '截图时机',
        component: 'select',
        fieldType: 'config',
        help: '控制截图发生在提取前还是提取后。',
        options: [
          { label: '提取前', value: 'before_extract' },
          { label: '提取后', value: 'after_extract' }
        ]
      },
      { key: 'captureSelector', label: '截图选择器', component: 'input', fieldType: 'selector', help: '留空截整页；填写 CSS 选择器则只截指定区域。', placeholder: '.list-wrapper' },
      { key: 'ensureNextVisible', label: '点击前检查可见', component: 'switch', fieldType: 'config', help: '点击下一页前先等待按钮可见。' },
      { key: 'ensureNextEnabled', label: '点击前检查可点击', component: 'switch', fieldType: 'config', help: '点击下一页前检测按钮是否处于可点击状态。' },
      { key: 'subflowNodeIds', label: '分页子流程节点', component: 'select', multiple: true, fieldType: 'config', help: '选择每一页都要重复执行的节点，按选择顺序依次执行。', options: [] },
      { key: 'extractNodeId', label: '提取节点(兼容)', component: 'select', fieldType: 'config', help: '旧版兼容字段，可不再使用。', options: [] },
      { key: 'storeNodeId', label: '存储节点(兼容)', component: 'select', fieldType: 'config', help: '旧版兼容字段，可不再使用。', options: [] }
    ],
  detail_loop: [
      { key: 'sourceNodeId', label: '来源列表节点', component: 'select', fieldType: 'config', help: '选择提供详情链接列表的提取节点。', options: [] },
      { key: 'urlField', label: '详情链接字段名', component: 'input', fieldType: 'config', help: '填写列表提取结果里保存详情链接的字段名，例如 detail_url。', placeholder: 'detail_url' },
      { key: 'waitSelector', label: '详情页等待选择器', component: 'input', fieldType: 'selector', help: '进入详情页后等待该元素出现，再执行详情提取。', placeholder: '.article, .detail-content' },
      { key: 'waitTimeout', label: '等待超时(ms)', component: 'number', fieldType: 'config', min: 0, max: 60000 },
      { key: 'detailExtractNodeId', label: '详情提取节点', component: 'select', fieldType: 'config', help: '选择进入详情页后要执行的数据提取节点。', options: [] },
      { key: 'detailStoreNodeId', label: '详情存储节点', component: 'select', fieldType: 'config', help: '选择详情提取后要执行的数据存储节点。', options: [] },
      { key: 'backToList', label: '采集后返回列表', component: 'switch', fieldType: 'config', help: '开启后每采集完一条详情都会自动返回列表页。' }
    ],
  browser_click: [
      { key: 'selector', label: '点击选择器', component: 'input', fieldType: 'selector', help: '填写需要点击的 CSS 选择器，例如按钮、分页、展开开关等。', placeholder: '.next-page' },
      { key: 'button', label: '按钮', component: 'select', fieldType: 'config', options: ['left', 'right', 'middle'].map((value) => ({ label: value, value })) },
      { key: 'timeout', label: '超时时间(ms)', component: 'number', fieldType: 'config', min: 0, max: 60000 }
    ],
  browser_input: [
      { key: 'selector', label: '输入框选择器', component: 'input', fieldType: 'selector', help: '填写输入框对应的 CSS 选择器，例如 #keyword。', placeholder: '#keyword' },
      { key: 'value', label: '输入内容', component: 'textarea', fieldType: 'value', help: '填写要输入到页面里的内容，也可以通过引用按钮选择上游节点数据。', rows: 4, placeholder: '支持引用上游节点数据' },
      { key: 'pressEnter', label: '输入后回车', component: 'switch', fieldType: 'config' },
      { key: 'clearFirst', label: '输入前清空', component: 'switch', fieldType: 'config' }
    ],
  browser_wait: [
      {
        key: 'type',
        label: '等待类型',
        component: 'select',
        fieldType: 'config',
        options: [
          { label: 'selector', value: 'selector' },
          { label: 'navigation', value: 'navigation' },
          { label: 'timeout', value: 'timeout' },
          { label: 'function', value: 'function' }
        ]
      },
      { key: 'value', label: '等待值', component: 'input', fieldType: 'selector', help: '不同等待类型对应不同值：selector 填 CSS 选择器，timeout 填毫秒数，function 填 JS 条件。', placeholder: '.content / 1000 / () => window.done' },
      { key: 'timeout', label: '超时时间(ms)', component: 'number', fieldType: 'config', min: 0, max: 60000 }
    ],
  browser_screenshot: [
      {
        key: 'selector',
        label: '元素选择器(CSS)',
        component: 'input',
        fieldType: 'selector',
        help: '填写 CSS 选择器时只截该元素；留空则截当前整个页面。',
        placeholder: '例如 #main、.content、div.result-list，留空则截整个页面'
      },
      { key: 'fullPage', label: '整页截图', component: 'switch', fieldType: 'config' }
    ],
  log: [
      { key: 'message', label: '日志内容', component: 'textarea', fieldType: 'value', help: '写入执行日志里的文本，可用于调试流程中的中间结果。', rows: 4, placeholder: '例如：采集到 {{ inputs.prev.result.data.title }}' },
      {
        key: 'level',
        label: '日志级别',
        component: 'select',
        fieldType: 'config',
        options: ['info', 'warning', 'error'].map((value) => ({ label: value, value }))
      }
    ]
}

const configFields = computed<ConfigField[]>(() => {
  if (!selectedNode.value) return []
  const meta = getAllSpiderNodeMap(pluginNodes.value)[String(selectedNode.value.type || '')]
  if (Array.isArray(meta?.fields) && meta.fields.length) return meta.fields
  if (String(selectedNode.value.type || '') === 'data_store') return getDataStoreFields((selectedNode.value.data || {}) as Record<string, any>)
  const configType = String(selectedNode.value.type || '')
  return configFieldMap[configType] || []
})

const previewDataStoreFields = computed<ConfigField[]>(() => {
  if (!activePaletteMeta.value) return []
  return getDataStoreFields((activePaletteMeta.value.defaults || {}) as Record<string, any>)
})

const selectedStoreMappings = computed<Array<{ sourceKey: string; columnName: string }>>({
  get() {
    return (fieldModel.value.columnMappings as Array<{ sourceKey: string; columnName: string }>) || []
  },
  set(value) {
    fieldModel.value = {
      ...fieldModel.value,
      columnMappings: value
    }
  }
})

const previewStoreMappings = computed<Array<{ sourceKey: string; columnName: string }>>(() => {
  const defaults = (activePaletteMeta.value?.defaults || {}) as Record<string, any>
  return defaults.columnMappings || []
})

const jsonFieldKeys = computed(() => {
  if (!selectedNode.value) return []
  if (selectedNode.value.type === 'http_request') return ['headers']
  return []
})

const prettyResult = computed(() => JSON.stringify(executionResult.value?.context || executionResult.value?.data || [], null, 2))

const nodeResultCards = computed(() => {
  const contextNodes = executionResult.value?.context?.nodes || {}
  return Object.entries(contextNodes)
    .filter(([, state]) => Boolean((state as NodeExecutionState).result))
    .map(([nodeId, state]) => {
      const executionState = state as NodeExecutionState
      const node = nodes.value.find((item) => item.id === nodeId)
      const nodeType = String(node?.type || '')
      const label = String(node?.data?.label || getAllSpiderNodeMap(pluginNodes.value)[nodeType]?.label || nodeType || nodeId)
      const result = executionState.result as NodeResult
      return {
        nodeId,
        nodeType: nodeType || nodeId,
        label,
        status: executionState.status,
        summary: buildResultSummary(nodeType, result),
        screenshot: getNodeScreenshot(result),
        pageResults: Array.isArray(result.raw?.page_results) ? result.raw.page_results : [],
        hasLargeRaw: hasLargeRawPayload(result),
        resultText: JSON.stringify(buildPreviewResult(result, Boolean(expandedRawNodeIds[nodeId])), null, 2)
      }
    })
})

watch(
  selectedNode,
  (node) => {
    if (!node) {
      jsonText.value = ''
      return
    }

    if (jsonFieldKeys.value.length) {
      const jsonObject = Object.fromEntries(jsonFieldKeys.value.map((key) => [key, node.data?.[key] ?? {}]))
      jsonText.value = JSON.stringify(jsonObject, null, 2)
    } else {
      jsonText.value = ''
    }
  },
  { immediate: true }
)

watch(
  () => route.params.id,
  async (value) => {
    if (!value) return
    await loadTask(Number(value))
  },
  { immediate: true }
)

onMounted(() => {
  refreshNodeLibrary()
  window.addEventListener(CUSTOM_NODE_EVENT, refreshNodeLibrary)
  window.addEventListener('keydown', handleGlobalKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener(CUSTOM_NODE_EVENT, refreshNodeLibrary)
  window.removeEventListener('keydown', handleGlobalKeydown)
})

function syncCollapsedGroups() {
  for (const group of groupedNodeList.value) {
    if (!(group.key in collapsedGroups)) {
      collapsedGroups[group.key] = false
    }
  }
}

function refreshNodeLibrary() {
  fetchPluginNodes()
    .then((data) => {
      pluginNodes.value = data
      nodeLibraryList.value = getAllSpiderNodeList(pluginNodes.value)
      groupedNodeList.value = getAllSpiderNodeGroups(pluginNodes.value)
      syncCollapsedGroups()
    })
    .catch(() => {
      pluginNodes.value = []
      nodeLibraryList.value = getAllSpiderNodeList([])
      groupedNodeList.value = getAllSpiderNodeGroups([])
      syncCollapsedGroups()
    })
}

function findNodeMetaByType(type: string) {
  return nodeLibraryList.value.find((item) => item.type === type) || getAllSpiderNodeMap(pluginNodes.value)[type]
}

function clonePlainValue<T>(value: T): T {
  try {
    return JSON.parse(JSON.stringify(value)) as T
  } catch {
    return value
  }
}

function buildNode(type: string, position?: XYPosition): Node {
  const meta = findNodeMetaByType(type)
  if (!meta) {
    throw new Error(`节点元数据不存在: ${type}`)
  }

  const fieldDefaults = Object.fromEntries((meta.fields || []).map((field) => [field.key, field.defaultValue ?? '']))
  const defaults = clonePlainValue(meta.defaults || {})

  return {
    id: uuidv4(),
    type,
    position: position || { x: 120 + nodes.value.length * 30, y: 120 + nodes.value.length * 20 },
    data: {
      ...fieldDefaults,
      ...defaults,
      label: meta.label,
      description: meta.description,
      color: meta.color,
      icon: meta.icon
    },
    sourcePosition: Position.Right,
    targetPosition: Position.Left
  }
}

function getNodeScreenshot(result: NodeResult) {
  if (typeof result.raw?.screenshot === 'string') return result.raw.screenshot
  if (typeof result.data?.screenshot === 'string') return result.data.screenshot
  return ''
}

function hasLargeRawPayload(result: NodeResult) {
  return typeof result.raw?.html === 'string' || typeof result.raw?.body === 'string'
}

function buildPreviewResult(result: NodeResult, expanded = false) {
  const cloneValue = (value: any): any => {
    if (Array.isArray(value)) return value.map(cloneValue)
    if (value && typeof value === 'object') {
      return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, cloneValue(item)]))
    }
    if (typeof value === 'string') {
      if (value.startsWith('data:image/')) return '[图片数据已省略，缩略图见上方]'
      if (!expanded && value.startsWith('<!DOCTYPE html')) return '[HTML 内容已折叠，点击“查看详情”展开]'
      if (value.length > 400) return `${value.slice(0, 400)} ...[已截断]`
    }
    return value
  }

  return cloneValue(result)
}

function toggleRawExpand(nodeId: string) {
  expandedRawNodeIds[nodeId] = !expandedRawNodeIds[nodeId]
}

function openScreenshotPreview(screenshot: string) {
  activeScreenshot.value = screenshot
  screenshotPreviewVisible.value = true
}

function buildResultSummary(nodeType: string, result: NodeResult) {
  const data = result.data || {}
  const raw = result.raw || {}

  if (!result.success) {
    return `执行失败：${result.error?.message || '未知错误'}`
  }

  if (nodeType === 'http_request') {
    const status = raw.status ?? data.status ?? '-'
    const body = typeof raw.body === 'string' ? raw.body.slice(0, 80) : typeof data.text === 'string' ? data.text.slice(0, 80) : ''
    return `HTTP 状态 ${status}${body ? `，响应预览：${body}` : ''}`
  }

  if (nodeType === 'page_crawl') {
    return `${data.show_browser ? '可见浏览器' : '无头浏览器'}，页面标题：${String(data.title || '-')}`
  }

  if (nodeType === 'data_extract') {
    const count = Array.isArray(data) ? data.length : Array.isArray(raw.data) ? raw.data.length : 0
    return `提取字段数：${count}`
  }

  if (nodeType === 'data_store') {
    return `已写入集合：${String(data.collection || raw.collection || 'default')}`
  }

  if (nodeType === 'pagination_loop') {
    return `分页完成：共 ${String(data.pages || 0)} 页，停止于第 ${String(data.stopped_page || 0)} 页，停止原因：${getPaginationStopReasonLabel(String(data.stopped_reason || '-'))}`
  }

  if (nodeType === 'detail_loop') {
    return `详情采集完成：共 ${String(data.items_count || 0)} 条，成功处理 ${String(data.processed_count || 0)} 条`
  }

  if (nodeType === 'browser_screenshot') {
    return raw.selector ? `已截取元素：${String(raw.selector)}` : '已截取当前浏览器页面'
  }

  if (nodeType === 'log') {
    return `日志内容：${String(data.message || raw.message || '-')}`
  }

  const keys = Object.keys(data || {})
  return keys.length ? `返回字段：${keys.join(', ')}` : '该节点没有返回字段'
}

function getStatusLabel(status: string) {
  const map: Record<string, string> = {
    running: '执行中',
    success: '成功',
    failed: '失败',
    completed: '已完成'
  }

  return map[status] || status
}

function getNodeTypeLabel(nodeType: string) {
  return getAllSpiderNodeMap(pluginNodes.value)[nodeType]?.label || nodeType
}

function getPaginationStopReasonLabel(reason: string) {
  const map: Record<string, string> = {
    max_pages: '达到最大页数',
    next_not_found: '未找到下一页按钮',
    next_disabled: '下一页按钮已禁用',
    next_selector_missing: '未配置下一页选择器',
    next_not_clickable: '下一页按钮不可点击',
    stop_condition: '满足停止条件表达式'
  }
  return map[reason] || reason
}

function addNode(type: string) {
  const node = buildNode(type)
  nodes.value = [...nodes.value, node]
  selectedNodeId.value = node.id
  activePaletteType.value = type
  nextTick(() => fitViewSafe())
}

function handlePaletteDoubleClick(type: string) {
  safeAddNode(type)
}

function safeAddNode(type: string) {
  try {
    addNode(type)
    ElMessage.success('节点已添加到流程画布')
  } catch (error) {
    const message = error instanceof Error ? error.message : '未知错误'
    ElMessage.error(`添加节点失败：${message}`)
  }
}

function selectPaletteNode(type: string) {
  activePaletteType.value = type
  selectedNodeId.value = ''
}

function getPreviewValue(key: string) {
  const defaults = (activePaletteMeta.value?.defaults || {}) as Record<string, unknown>
  return defaults[key] as any
}

function flattenObjectPaths(value: any, prefix = ''): string[] {
  if (value === null || value === undefined) return []
  if (Array.isArray(value)) {
    if (!value.length) return prefix ? [prefix] : []
    return flattenObjectPaths(value[0], `${prefix}0.`).map((item) => item.replace(/^0\./, '0.'))
  }
  if (typeof value === 'object') {
    const paths: string[] = []
    for (const [key, item] of Object.entries(value)) {
      const nextPrefix = prefix ? `${prefix}${key}` : key
      const childPaths = flattenObjectPaths(item, `${nextPrefix}.`)
      if (childPaths.length) {
        paths.push(...childPaths)
      } else {
        paths.push(nextPrefix)
      }
    }
    return paths
  }
  return prefix ? [prefix.slice(0, -1)] : []
}

function buildFieldTree(value: any, prefix = ''): any[] {
  if (value === null || value === undefined) return []
  if (Array.isArray(value)) {
    if (!value.length) return []
    const currentPath = prefix ? `${prefix}.0` : '0'
    return [
      {
        label: '[0]',
        value: currentPath,
        isLeaf: typeof value[0] !== 'object' || value[0] === null,
        children: buildFieldTree(value[0], currentPath)
      }
    ]
  }
  if (typeof value === 'object') {
    return Object.entries(value).map(([key, child]) => {
      const currentPath = prefix ? `${prefix}.${key}` : key
      const children = buildFieldTree(child, currentPath)
      return {
        label: key,
        value: currentPath,
        isLeaf: children.length === 0,
        children
      }
    })
  }
  return []
}

function getDataStoreFields(data: Record<string, any>): ConfigField[] {
  const storageType = data.storageType || 'text'
  const common: ConfigField[] = [
    { key: 'collection', label: '集合名称', component: 'input', fieldType: 'config', help: '用于标记本次输出数据的逻辑集合名。', placeholder: 'default' },
    {
      key: 'storageType',
      label: '保存类型',
      component: 'select',
      fieldType: 'config',
      help: '选择把当前结果保存成文本、Excel 或数据库。',
      options: [
        { label: '文本', value: 'text' },
        { label: 'Excel', value: 'excel' },
        { label: '数据库', value: 'database' }
      ]
    },
    { key: 'dataKey', label: '读取字段', component: 'input', fieldType: 'value', help: '指定当前节点要保存哪部分数据；留空时默认使用当前上下文主输出。', placeholder: '支持引用表达式，留空则取当前上下文结果' }
  ]

  if (storageType === 'text') {
    return [
      ...common,
      {
        key: 'textFormat',
        label: '文本类型',
        component: 'select',
        fieldType: 'config',
        help: '文本模式支持 JSON、CSV、TXT 三种格式。',
        options: [
          { label: 'JSON', value: 'json' },
          { label: 'CSV', value: 'csv' },
          { label: 'TXT', value: 'txt' }
        ]
      },
      { key: 'fileName', label: '文件名', component: 'input', fieldType: 'config', help: '保存文件时使用的名称，不用填写扩展名。', placeholder: '例如 result_001' },
      { key: 'outputDir', label: '保存路径', component: 'input', fieldType: 'config', help: '文本文件输出目录。', placeholder: './data/exports' }
    ]
  }

  if (storageType === 'excel') {
    return [
      ...common,
      { key: 'fileName', label: '文件名', component: 'input', fieldType: 'config', help: 'Excel 文件名，不用填写 .xlsx。', placeholder: '例如 export_result' },
      { key: 'outputDir', label: '保存路径', component: 'input', fieldType: 'config', help: 'Excel 文件输出目录。', placeholder: './data/exports' }
    ]
  }

  const dbType = data.dbType || 'sqlite'
  const databaseFields: ConfigField[] = dbType === 'sqlite'
    ? [
        { key: 'databaseAddress', label: '数据库地址', component: 'input', fieldType: 'config', help: 'SQLite 使用本地数据库文件路径。', placeholder: './data/autospider_outputs.db' }
      ]
    : [
        { key: 'host', label: '主机地址', component: 'input', fieldType: 'config', help: '数据库服务器地址。', placeholder: '127.0.0.1' },
        { key: 'port', label: '端口', component: 'input', fieldType: 'config', help: 'MySQL 默认 3306，PostgreSQL 默认 5432。', placeholder: '3306 / 5432' },
        { key: 'databaseName', label: '数据库名', component: 'input', fieldType: 'config', help: '要连接的数据库名。', placeholder: 'autospider' },
        { key: 'username', label: '用户名', component: 'input', fieldType: 'config', help: '数据库登录用户名。', placeholder: 'root' },
        { key: 'password', label: '密码', component: 'input', fieldType: 'config', help: '数据库登录密码。', placeholder: 'password' }
      ]

  return [
    ...common,
    {
      key: 'dbType',
      label: '数据库类型',
      component: 'select',
      fieldType: 'config',
      help: '支持 sqlite / mysql / postgresql 三种数据库。',
      options: [
        { label: 'SQLite', value: 'sqlite' },
        { label: 'MySQL', value: 'mysql' },
        { label: 'PostgreSQL', value: 'postgresql' }
      ]
    },
    ...databaseFields,
    { key: 'tableName', label: '表名', component: 'input', fieldType: 'config', help: '数据库模式下写入的数据表名。', placeholder: 'default' }
  ]
}

function getSourceKey(key: string) {
  return `${key}__source`
}

function allowFieldReference(field: ConfigField) {
  return field.fieldType === 'value'
}

function getFieldOptions(field: ConfigField) {
  if (field.key === 'subflowNodeIds') {
    return nodes.value
      .filter((item) => !['page_crawl', 'pagination_loop'].includes(String(item.type)) && item.id !== selectedNode.value?.id)
      .map((item) => ({ label: `${String(item.data?.label || item.type)} · ${item.id}`, value: item.id }))
  }
  if (field.key === 'extractNodeId') {
    return nodes.value
      .filter((item) => item.type === 'data_extract')
      .map((item) => ({ label: `${String(item.data?.label || item.type)} · ${item.id}`, value: item.id }))
  }
  if (field.key === 'storeNodeId') {
    return nodes.value
      .filter((item) => item.type === 'data_store')
      .map((item) => ({ label: `${String(item.data?.label || item.type)} · ${item.id}`, value: item.id }))
  }
  if (field.key === 'sourceNodeId') {
    return nodes.value
      .filter((item) => item.type === 'data_extract')
      .map((item) => ({ label: `${String(item.data?.label || item.type)} · ${item.id}`, value: item.id }))
  }
  if (field.key === 'detailExtractNodeId') {
    return nodes.value
      .filter((item) => item.type === 'data_extract')
      .map((item) => ({ label: `${String(item.data?.label || item.type)} · ${item.id}`, value: item.id }))
  }
  if (field.key === 'detailStoreNodeId') {
    return nodes.value
      .filter((item) => item.type === 'data_store')
      .map((item) => ({ label: `${String(item.data?.label || item.type)} · ${item.id}`, value: item.id }))
  }
  return field.options || []
}

function openReferenceDialog(fieldKey: string) {
  referenceTargetKey.value = fieldKey
  referenceForm.sourceType = 'prev'
  referenceForm.nodeId = referenceNodeOptions.value[0]?.value || ''
  referenceForm.scope = 'result.data'
  referenceForm.path = ''
  referenceDialogVisible.value = true
}

function applyReferenceExpression() {
  if (!selectedNode.value || !referenceTargetKey.value) return
  updateNodeData(selectedNode.value.id, {
    [referenceTargetKey.value]: referenceExpression.value
  })
  referenceDialogVisible.value = false
  ElMessage.success('已插入节点引用表达式')
}

function toggleGroup(key: string) {
  collapsedGroups[key] = !collapsedGroups[key]
}

function handleConnect(connection: Connection) {
  edges.value = addEdge(
    {
      ...connection,
      id: uuidv4(),
      animated: true,
      style: { stroke: '#64748b', strokeWidth: 1.5 }
    },
    edges.value
  ) as Edge[]
  applyEdgeSelectionStyles()
}

function handleNodeClick(event: { node: Node }) {
  selectedNodeId.value = event.node.id
  clearSelectedEdge()
}

function handleEdgeClick(payload: any, edgeArg?: Edge) {
  const edge = payload?.edge || edgeArg || payload
  if (!edge?.id) return
  selectedEdgeId.value = edge.id
  applyEdgeSelectionStyles()
  selectedNodeId.value = ''
}

function updateNodeData(nodeId: string, partial: Record<string, unknown>) {
  nodes.value = nodes.value.map((item) =>
    item.id === nodeId
      ? {
          ...item,
          data: {
            ...item.data,
            ...partial
          }
        }
      : item
  )
}

function addSelector() {
  selectorList.value = [...selectorList.value, { name: '', expr: '', type: 'css' }]
}

function addStoreMapping() {
  selectedStoreMappings.value = [...selectedStoreMappings.value, { sourceKey: '', columnName: '' }]
}

function removeStoreMapping(index: number) {
  selectedStoreMappings.value = selectedStoreMappings.value.filter((_, currentIndex) => currentIndex !== index)
}

function openMappingDialog(index: number) {
  activeMappingIndex.value = index
  mappingForm.nodeId = referenceNodeOptions.value[0]?.value || ''
  mappingForm.scope = 'result.data'
  mappingForm.path = ''
  mappingDialogVisible.value = true
}

function applyMappingExpression() {
  if (activeMappingIndex.value < 0 || !mappingExpression.value || !selectedStoreMappings.value[activeMappingIndex.value]) return
  const nextMappings = [...selectedStoreMappings.value]
  nextMappings[activeMappingIndex.value] = {
    ...nextMappings[activeMappingIndex.value],
    sourceKey: mappingExpression.value
  }
  selectedStoreMappings.value = nextMappings
  mappingDialogVisible.value = false
}

function handleMappingTreeClick(data: { value: string; isLeaf?: boolean }) {
  if (!data.isLeaf) return
  mappingForm.path = data.value
}

function autoGenerateStoreMappings() {
  if (!referenceNodeOptions.value.length || !executionResult.value?.context?.nodes) {
    ElMessage.warning('请先运行一次上游节点，再自动生成字段映射')
    return
  }
  const nodeId = referenceNodeOptions.value[0].value
  const state = executionResult.value.context.nodes[nodeId]
  const source = state?.result?.data
  const paths = flattenObjectPaths(source)
  if (!paths.length) {
    ElMessage.warning('当前没有可自动生成的字段')
    return
  }
  selectedStoreMappings.value = paths.map((path) => ({
    sourceKey: `{{ nodes.${nodeId}.result.data.${path} }}`,
    columnName: path.split('.').pop() || path
  }))
  ElMessage.success('已根据上游结果自动生成字段映射')
}

async function handleTestDatabase() {
  testingDatabase.value = true
  try {
    const result = await testPluginDatabase({
      dbType: fieldModel.value.dbType || 'sqlite',
      databaseAddress: fieldModel.value.databaseAddress || './data/autospider_outputs.db',
      host: fieldModel.value.host || '127.0.0.1',
      port: fieldModel.value.port ? Number(fieldModel.value.port) : undefined,
      databaseName: fieldModel.value.databaseName || 'autospider',
      username: fieldModel.value.username || '',
      password: fieldModel.value.password || ''
    })
    if (result.success) {
      ElMessage.success(`${result.message}：${result.databaseAddress}`)
    } else {
      ElMessage.error(result.message)
    }
  } catch {
    ElMessage.error('数据库连接测试失败')
  } finally {
    testingDatabase.value = false
  }
}

function removeSelector(index: number) {
  selectorList.value = selectorList.value.filter((_, currentIndex) => currentIndex !== index)
}

function removeCurrentNode() {
  if (!selectedNode.value) return
  const nodeId = selectedNode.value.id
  nodes.value = nodes.value.filter((item) => item.id !== nodeId)
  edges.value = edges.value.filter((item) => item.source !== nodeId && item.target !== nodeId)
  selectedNodeId.value = ''
}

function removeSelectedEdge() {
  if (!selectedEdgeId.value) return
  edges.value = edges.value.filter((item) => item.id !== selectedEdgeId.value)
  clearSelectedEdge()
  ElMessage.success('连线已删除')
}

function isTypingTarget(target: EventTarget | null) {
  if (!(target instanceof HTMLElement)) return false
  if (target.isContentEditable) return true
  const tagName = target.tagName
  return tagName === 'INPUT' || tagName === 'TEXTAREA' || tagName === 'SELECT' || Boolean(target.closest('.el-input, .el-textarea, .el-select'))
}

function handleGlobalKeydown(event: KeyboardEvent) {
  if (!selectedEdgeId.value) return
  if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return
  if (event.key !== 'Delete' && event.key !== 'Backspace') return
  if (isTypingTarget(event.target)) return
  event.preventDefault()
  removeSelectedEdge()
}

function clearSelectedEdge() {
  selectedEdgeId.value = ''
  applyEdgeSelectionStyles()
}

function applyEdgeSelectionStyles() {
  edges.value = edges.value.map((edge) => ({
    ...edge,
    animated: edge.animated ?? true,
    style: edge.id === selectedEdgeId.value
      ? { stroke: '#2563eb', strokeWidth: 3 }
      : { stroke: '#64748b', strokeWidth: 1.5 }
  }))
}

function applyJsonFields() {
  if (!selectedNode.value || !jsonFieldKeys.value.length || !jsonText.value.trim()) return
  try {
    const parsed = JSON.parse(jsonText.value)
    updateNodeData(selectedNode.value.id, parsed)
  } catch {
    ElMessage.warning('JSON 参数格式不正确，未保存该部分内容')
  }
}

async function loadTask(id: number) {
  const task = await fetchSpiderTask(id)
  hydrateTask(task)
}

function hydrateTask(task: SpiderTask) {
  taskId.value = task.id
  form.name = task.name
  form.description = task.description || ''
  nodes.value = (task.flow_data?.nodes || []).map((node) => ({
    ...node,
    sourcePosition: Position.Right,
    targetPosition: Position.Left,
    data: {
      ...node.data,
      label: node.data?.label || getAllSpiderNodeMap(pluginNodes.value)[String(node.type)]?.label || node.type,
      description: node.data?.description || getAllSpiderNodeMap(pluginNodes.value)[String(node.type)]?.description || '',
      color: node.data?.color || getAllSpiderNodeMap(pluginNodes.value)[String(node.type)]?.color,
      icon: node.data?.icon || getAllSpiderNodeMap(pluginNodes.value)[String(node.type)]?.icon
    }
  })) as Node[]
  edges.value = (task.flow_data?.edges || []).map((edge) => ({
    ...edge,
    animated: edge.animated ?? true,
    style: edge.style || { stroke: '#64748b', strokeWidth: 1.5 }
  }))
  applyEdgeSelectionStyles()
  selectedNodeId.value = nodes.value[0]?.id || ''
  nextTick(() => fitViewSafe())
}

function validateBeforeSave() {
  if (!form.name.trim()) {
    ElMessage.warning('请先填写任务名称')
    return false
  }
  if (!nodes.value.length) {
    ElMessage.warning('至少添加一个节点后再保存')
    return false
  }
  return true
}

async function saveFlow(showSuccess = true) {
  if (!validateBeforeSave()) return
  saving.value = true
  try {
    const payload = {
      name: form.name.trim(),
      description: form.description.trim(),
      flow_data: {
        nodes: serializeNodes(),
        edges: edges.value
      }
    }

    if (taskId.value) {
      await updateSpiderTask(taskId.value, payload)
    } else {
      const created = await createSpiderTask(payload)
      taskId.value = created.id
      router.replace(`/spider/editor/${created.id}`)
    }

    if (showSuccess) ElMessage.success('流程已保存')
  } catch {
    ElMessage.error('保存失败，请检查服务是否可用')
  } finally {
    saving.value = false
  }
}

async function runFlow() {
  await saveFlow(false)
  if (!taskId.value) return

  running.value = true
  try {
    executionResult.value = await runSpiderTask(taskId.value)
    resultVisible.value = true
    if (executionResult.value.status === 'completed') {
      ElMessage.success('流程运行完成')
    } else {
      ElMessage.error(executionResult.value.error || '流程运行失败')
    }
  } catch {
    ElMessage.error('流程运行失败')
  } finally {
    running.value = false
  }
}

async function resetCanvas() {
  try {
    await ElMessageBox.confirm('确认清空当前画布吗？此操作不会删除任务本身。', '清空画布', {
      type: 'warning'
    })
    const flow = createEmptyFlowData()
    nodes.value = flow.nodes as Node[]
    edges.value = flow.edges
    selectedNodeId.value = ''
  } catch {
    // cancel
  }
}

function fitViewSafe() {
  nextTick(() => {
    fitView({ padding: 0.2, duration: 250 })
  })
}

function goBack() {
  router.push('/spider/tasks')
}

function handleSaveClick() {
  void saveFlow()
}

function serializeNodes() {
  return nodes.value.map((node) => ({
    id: node.id,
    type: String(node.type || 'default'),
    position: node.position,
    data: { ...(node.data || {}) }
  }))
}

watch(resultVisible, (visible) => {
  if (!visible) {
    executionResult.value = null
  }
})
</script>

<style scoped>
.spider-editor-page {
  display: grid;
  gap: 8px;
}

.editor-topbar {
  padding: 12px 16px;
  border-radius: 18px;
  background:
    radial-gradient(circle at left top, rgb(37 99 235 / 18%), transparent 26%),
    radial-gradient(circle at right bottom, rgb(14 165 233 / 16%), transparent 24%),
    linear-gradient(135deg, #fff, #eff6ff 58%, #f8fafc);
  border: 1px solid rgb(148 163 184 / 18%);
}

.editor-topbar__main {
  display: flex;
  justify-content: space-between;
  gap: 16px;
}

.editor-topbar__eyebrow {
  margin: 0 0 4px;
  color: #2563eb;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.editor-topbar__title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.editor-topbar__fields-row {
  align-items: center;
}

.editor-name-input {
  width: 260px;
}

.editor-desc-input {
  width: min(520px, 100%);
}

.editor-topbar__actions {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.editor-body {
  min-height: 0;
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr) 360px;
  gap: 8px;
}

.editor-panel,
.editor-canvas-wrap {
  min-height: 0;
  border-radius: 18px;
  background: white;
  border: 1px solid rgb(148 163 184 / 16%);
  box-shadow: 0 18px 40px rgb(15 23 42 / 5%);
}

.editor-panel {
  padding: 14px;
  overflow: auto;
}

.panel-section + .panel-section {
  margin-top: 22px;
}

.panel-section__title {
  margin-bottom: 10px;
  color: #0f172a;
  font-size: 14px;
  font-weight: 700;
}

.palette-grid {
  display: grid;
  gap: 10px;
}

.palette-group-list {
  display: grid;
  gap: 14px;
}

.palette-group {
  display: grid;
  gap: 10px;
  padding: 10px;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: linear-gradient(180deg, #f8fafc, #ffffff);
}

.palette-group__header {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  width: 100%;
  padding: 8px 10px;
  border-radius: 12px;
  background: #e2e8f0;
  border: 1px solid #cbd5e1;
  text-align: left;
  cursor: pointer;
}

.palette-group__header:hover {
  background: #dbeafe;
  border-color: #93c5fd;
}

.palette-group__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 10px;
  background: #ffffff;
  color: #0f172a;
  flex-shrink: 0;
}

.palette-group__title {
  color: #020617;
  font-size: 13px;
  font-weight: 700;
}

.palette-group__desc {
  margin-top: 2px;
  color: #475569;
  font-size: 10px;
  line-height: 1.4;
}

.palette-group__arrow {
  margin-left: auto;
  color: #334155;
  font-size: 16px;
  line-height: 1;
}

.palette-grid {
  padding: 2px;
}

.palette-card {
  position: relative;
  display: flex;
  gap: 12px;
  width: 100%;
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #fff;
  text-align: left;
  cursor: pointer;
  transition: 0.2s ease;
}

.palette-card:hover {
  border-color: #93c5fd;
  transform: translateY(-1px);
  box-shadow: 0 12px 24px rgb(37 99 235 / 8%);
}

.palette-card--active {
  border-color: #60a5fa;
  background: linear-gradient(180deg, #eff6ff, #ffffff);
  box-shadow: 0 0 0 1px rgb(96 165 250 / 35%);
}

.palette-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  font-size: 18px;
  flex-shrink: 0;
}

.palette-card__body {
  display: grid;
  gap: 4px;
  flex: 1;
}

.palette-card__body strong {
  color: #0f172a;
  font-size: 14px;
}

.palette-card__body small {
  color: #64748b;
  font-size: 12px;
  line-height: 1.5;
}

.palette-card__action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  margin-top: auto;
  border-radius: 8px;
  background: #eff6ff;
  color: #2563eb;
  flex-shrink: 0;
}

.overview-list {
  display: grid;
  gap: 10px;
}

.overview-list__item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  border-radius: 14px;
  background: #f8fafc;
  color: #64748b;
}

.overview-list__item strong {
  color: #0f172a;
}

.editor-canvas-wrap {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.editor-canvas-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 12px 14px 0;
}

.editor-canvas-header h3 {
  margin: 0;
  color: #0f172a;
  font-size: 16px;
}

.editor-canvas-header p {
  margin: 4px 0 0;
  color: #64748b;
  font-size: 12px;
}

.editor-canvas {
  flex: 1;
  min-height: 620px;
  padding: 8px;
}

.spider-flow {
  height: 100%;
  border-radius: 14px;
  background: linear-gradient(180deg, #f8fbff, #f8fafc);
}

.selected-node-card {
  display: flex;
  gap: 12px;
  padding: 14px;
  border-radius: 18px;
  background: color-mix(in srgb, var(--accent) 8%, white);
  border: 1px solid color-mix(in srgb, var(--accent) 20%, white);
  margin-bottom: 16px;
}

.selected-node-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--accent) 14%, white);
  color: var(--accent);
  font-size: 18px;
}

.selected-node-card__title {
  color: #0f172a;
  font-weight: 700;
}

.selected-node-card__desc {
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
  line-height: 1.5;
}

.config-form {
  display: grid;
  gap: 10px;
}

.config-form__label,
.config-form__block-header {
  color: #334155;
  font-size: 13px;
  font-weight: 600;
}

.config-form__label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.config-form__help {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border-radius: 999px;
  background: #e2e8f0;
  color: #475569;
  font-size: 11px;
  cursor: help;
}

.config-form__block-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 6px;
}

.config-form__number {
  width: 100%;
}

.config-form__control-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
  align-items: center;
}

.config-form__control-row--top {
  align-items: flex-start;
}

.config-form__hint {
  color: #94a3b8;
  font-size: 12px;
}

.config-form__footer {
  padding-top: 12px;
}

.selector-card {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: 14px;
  background: #f8fafc;
}

.selector-card--disabled {
  opacity: 0.9;
}

.empty-config-state {
  display: grid;
  place-items: center;
  gap: 10px;
  min-height: 240px;
  color: #94a3b8;
  text-align: center;
}

.empty-config-state .iconify {
  font-size: 26px;
}

.result-panel {
  display: grid;
  gap: 16px;
}

.result-block {
  display: grid;
  gap: 12px;
}

.result-block__title {
  color: #0f172a;
  font-weight: 700;
}

.result-log-list {
  display: grid;
  gap: 10px;
  max-height: 280px;
  overflow: auto;
}

.result-log-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 14px;
  background: #f8fafc;
}

.result-node-list {
  display: grid;
  gap: 12px;
}

.result-node-card {
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #fff;
}

.result-node-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.result-node-card__title {
  color: #0f172a;
  font-size: 14px;
  font-weight: 700;
}

.result-node-card__meta {
  margin-top: 2px;
  color: #64748b;
  font-size: 12px;
}

.result-node-card__summary {
  margin-top: 10px;
  color: #334155;
  font-size: 13px;
  line-height: 1.5;
}

.result-page-list {
  display: grid;
  gap: 8px;
  margin-top: 10px;
}

.result-page-item {
  display: grid;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 10px;
  background: #f8fafc;
  color: #475569;
  font-size: 12px;
}

.result-page-item__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.result-page-item strong {
  color: #0f172a;
}

.result-page-item__image {
  width: 180px;
  max-width: 100%;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  cursor: zoom-in;
}

.result-node-card__image {
  display: block;
  width: 220px;
  max-width: 100%;
  margin-top: 10px;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 4px 14px rgb(15 23 42 / 8%);
  cursor: zoom-in;
}

.result-node-card__actions {
  margin-top: 10px;
}

.result-node-card__json {
  margin: 10px 0 0;
  padding: 12px;
  border-radius: 12px;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 11px;
  line-height: 1.5;
  overflow: auto;
}

.result-empty {
  padding: 14px;
  border-radius: 14px;
  background: #f8fafc;
  color: #94a3b8;
  font-size: 13px;
}

.result-json {
  margin: 0;
  padding: 16px;
  border-radius: 18px;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 12px;
  line-height: 1.6;
  overflow: auto;
}

.reference-dialog {
  display: grid;
  gap: 12px;
}

.reference-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.mapping-tree-wrap {
  max-height: 260px;
  overflow: auto;
  padding: 10px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #f8fafc;
}

.mapping-tree-node {
  display: inline-flex;
  align-items: center;
  padding: 2px 6px;
  border-radius: 8px;
  color: #334155;
}

.mapping-tree-node--leaf {
  cursor: pointer;
}

.mapping-tree-node--leaf:hover,
.mapping-tree-node--active {
  background: #eff6ff;
  color: #2563eb;
}

.screenshot-preview-wrap {
  display: flex;
  justify-content: center;
  align-items: center;
  max-height: 70vh;
  overflow: auto;
}

.screenshot-preview-image {
  max-width: 100%;
  border-radius: 14px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 8px 24px rgb(15 23 42 / 10%);
}

@media (max-width: 1400px) {
  .editor-body {
    grid-template-columns: 280px minmax(0, 1fr) 320px;
  }
}

@media (max-width: 1100px) {
  .editor-topbar__main,
  .editor-body {
    grid-template-columns: 1fr;
    display: grid;
  }

  .editor-topbar__actions {
    flex-wrap: wrap;
  }

  .editor-name-input,
  .editor-desc-input {
    width: 100%;
  }

  .editor-topbar__fields-row {
    flex-wrap: wrap;
  }
}
</style>
