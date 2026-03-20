<template>
  <div class="flow-node-card" :style="nodeStyle">
    <Handle type="target" :position="Position.Left" class="flow-handle" />
    <div class="flow-node-card__header">
      <span class="flow-node-card__icon">
        <Icon :icon="icon" />
      </span>
      <span class="flow-node-card__label">{{ label }}</span>
    </div>
    <p class="flow-node-card__desc">{{ description }}</p>
    <Handle type="source" :position="Position.Right" class="flow-handle" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Handle, Position } from '@vue-flow/core'
import { Icon } from '@iconify/vue'

defineOptions({ name: 'FlowNodeCard' })

const props = defineProps<{
  data?: {
    label?: string
    description?: string
    color?: string
    icon?: string
  }
}>()

const label = computed(() => props.data?.label || '节点')
const description = computed(() => props.data?.description || '配置节点参数')
const icon = computed(() => props.data?.icon || 'ri:node-tree')
const nodeStyle = computed(() => ({
  '--node-color': props.data?.color || '#409eff'
}))
</script>

<style scoped>
.flow-node-card {
  position: relative;
  min-width: 108px;
  max-width: 122px;
  padding: 6px 7px;
  border: 1px solid color-mix(in srgb, var(--node-color) 28%, white);
  border-radius: 8px;
  background:
    linear-gradient(180deg, color-mix(in srgb, var(--node-color) 10%, white), white 40%),
    white;
  box-shadow: 0 4px 10px rgb(15 23 42 / 6%);
}

.flow-node-card__header {
  display: flex;
  align-items: center;
  gap: 5px;
}

.flow-node-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border-radius: 4px;
  background: color-mix(in srgb, var(--node-color) 14%, white);
  color: var(--node-color);
  font-size: 10px;
}

.flow-node-card__label {
  color: #111827;
  font-size: 9px;
  font-weight: 700;
  line-height: 1.1;
}

.flow-node-card__desc {
  margin: 3px 0 0;
  color: #6b7280;
  font-size: 7px;
  line-height: 1.2;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.flow-handle {
  width: 6px;
  height: 6px;
  border: 1px solid white;
  background: var(--node-color);
}
</style>
