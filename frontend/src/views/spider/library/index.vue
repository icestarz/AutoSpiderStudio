<template>
  <div class="art-full-height spider-library-page">
    <section class="library-hero">
      <div>
        <p class="library-hero__eyebrow">Node Preview</p>
        <h2 class="library-hero__title">节点库预览</h2>
        <p class="library-hero__desc">集中查看节点分类、用途说明和默认配置，帮助你快速了解流程设计里可用的节点能力。</p>
      </div>
      <div class="library-hero__stats">
        <div class="library-stat">
          <strong>{{ categories.length }}</strong>
          <span>分类</span>
        </div>
        <div class="library-stat">
          <strong>{{ nodes.length }}</strong>
          <span>节点</span>
        </div>
      </div>
    </section>

    <section class="library-grid">
      <ElCard v-for="group in categories" :key="group.key" shadow="never" class="library-group-card">
        <template #header>
          <div class="library-group-card__header">
            <div class="library-group-card__title-wrap">
              <span class="library-group-card__icon">
                <Icon :icon="group.icon" />
              </span>
              <div>
                <div class="library-group-card__title">{{ group.label }}</div>
                <div class="library-group-card__desc">{{ group.description }}</div>
              </div>
            </div>
            <ElTag>{{ group.items.length }} 个</ElTag>
          </div>
        </template>

        <div class="library-node-list">
          <button
            v-for="item in group.items"
            :key="item.type"
            type="button"
            class="library-node-item"
            :class="{ 'library-node-item--active': activeType === item.type }"
            @click="activeType = item.type"
          >
            <span class="library-node-item__icon" :style="{ color: item.color, background: `${item.color}1a` }">
              <Icon :icon="item.icon" />
            </span>
            <span class="library-node-item__body">
              <strong>{{ item.label }}</strong>
              <small>{{ item.description }}</small>
            </span>
          </button>
        </div>
      </ElCard>
    </section>

    <ElCard v-if="activeNode" shadow="never" class="library-detail-card">
      <template #header>
        <div class="library-detail-card__header">
          <div class="library-detail-card__title-wrap">
            <span class="library-detail-card__icon" :style="{ color: activeNode.color, background: `${activeNode.color}1a` }">
              <Icon :icon="activeNode.icon" />
            </span>
            <div>
              <div class="library-detail-card__title">{{ activeNode.label }}</div>
              <div class="library-detail-card__meta">类型：{{ activeNode.type }} · 分类：{{ activeCategoryLabel }}</div>
            </div>
          </div>
          <ElTag effect="dark">默认配置</ElTag>
        </div>
      </template>

      <div class="library-detail-card__content">
        <p class="library-detail-card__desc">{{ activeNode.description }}</p>
        <pre class="library-detail-card__json">{{ activeDefaults }}</pre>
      </div>
    </ElCard>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElCard, ElTag } from 'element-plus'
import { Icon } from '@iconify/vue'
import type { SpiderNodeMeta } from '@/types/spider'
import { fetchPluginNodes } from '@/api/plugins'
import { CUSTOM_NODE_EVENT } from '../custom-nodes'
import { getAllSpiderNodeGroups, getAllSpiderNodeList, getAllSpiderNodeMap } from '../shared'

defineOptions({ name: 'SpiderLibraryPreviewPage' })

const pluginNodes = ref<SpiderNodeMeta[]>([])
const categories = ref(getAllSpiderNodeGroups(pluginNodes.value))
const nodes = ref(getAllSpiderNodeList(pluginNodes.value))
const activeType = ref(nodes.value[0]?.type || '')

const activeNode = computed(() => (activeType.value ? getAllSpiderNodeMap(pluginNodes.value)[activeType.value] : null))
const activeCategoryLabel = computed(() => categories.value.find((item) => item.key === activeNode.value?.category)?.label || '-')
const activeDefaults = computed(() => JSON.stringify(activeNode.value?.defaults || {}, null, 2))

async function refreshNodes() {
  pluginNodes.value = await fetchPluginNodes().catch(() => [])
  categories.value = getAllSpiderNodeGroups(pluginNodes.value)
  nodes.value = getAllSpiderNodeList(pluginNodes.value)
  if (!nodes.value.find((item) => item.type === activeType.value)) {
    activeType.value = nodes.value[0]?.type || ''
  }
}

onMounted(() => {
  void refreshNodes()
  window.addEventListener(CUSTOM_NODE_EVENT, refreshNodes)
})

onBeforeUnmount(() => {
  window.removeEventListener(CUSTOM_NODE_EVENT, refreshNodes)
})
</script>

<style scoped>
.spider-library-page {
  display: grid;
  gap: 12px;
  height: 100%;
  overflow: auto;
}

.library-hero {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 24px 28px;
  border-radius: 24px;
  background: linear-gradient(135deg, #fff7ed, #ffffff 45%, #eff6ff);
  border: 1px solid rgb(148 163 184 / 16%);
}

.library-hero__eyebrow {
  margin: 0 0 8px;
  color: #c2410c;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.library-hero__title {
  margin: 0;
  color: #0f172a;
  font-size: 28px;
}

.library-hero__desc {
  margin: 10px 0 0;
  max-width: 720px;
  color: #64748b;
  line-height: 1.7;
}

.library-hero__stats {
  display: flex;
  gap: 12px;
}

.library-stat {
  display: grid;
  place-items: center;
  min-width: 96px;
  padding: 16px;
  border-radius: 18px;
  background: white;
  box-shadow: 0 10px 24px rgb(15 23 42 / 6%);
}

.library-stat strong {
  color: #0f172a;
  font-size: 26px;
}

.library-stat span {
  color: #64748b;
  font-size: 12px;
}

.library-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.library-group-card__header,
.library-detail-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.library-group-card__title-wrap,
.library-detail-card__title-wrap {
  display: flex;
  gap: 10px;
}

.library-group-card__icon,
.library-detail-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 12px;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 18px;
}

.library-group-card__title,
.library-detail-card__title {
  color: #0f172a;
  font-size: 15px;
  font-weight: 700;
}

.library-group-card__desc,
.library-detail-card__meta {
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
}

.library-node-list {
  display: grid;
  gap: 10px;
}

.library-node-item {
  display: flex;
  gap: 12px;
  width: 100%;
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  background: #fff;
  text-align: left;
  cursor: pointer;
}

.library-node-item--active {
  border-color: #60a5fa;
  background: linear-gradient(180deg, #eff6ff, #ffffff);
}

.library-node-item__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 12px;
  font-size: 18px;
}

.library-node-item__body {
  display: grid;
  gap: 4px;
}

.library-node-item__body strong {
  color: #0f172a;
  font-size: 14px;
}

.library-node-item__body small,
.library-detail-card__desc {
  color: #64748b;
  font-size: 12px;
  line-height: 1.6;
}

.library-detail-card__content {
  display: grid;
  gap: 12px;
}

.library-detail-card__desc {
  margin: 0;
}

.library-detail-card__json {
  margin: 0;
  padding: 16px;
  border-radius: 18px;
  background: #0f172a;
  color: #e2e8f0;
  font-size: 12px;
  line-height: 1.6;
  overflow: auto;
}

@media (max-width: 1100px) {
  .library-grid {
    grid-template-columns: 1fr;
  }

  .library-hero {
    flex-direction: column;
  }
}
</style>
