import type { Edge, XYPosition } from '@vue-flow/core'

export type SpiderTaskStatus = 'draft' | 'running' | 'paused' | 'completed' | 'failed'

export interface SpiderNodeData {
  label?: string
  description?: string
  color?: string
  icon?: string
  [key: string]: unknown
}

export interface SpiderNode {
  id: string
  type: string
  position: XYPosition
  data: SpiderNodeData
}

export interface SpiderFlowData {
  nodes: SpiderNode[]
  edges: Edge[]
}

export interface SpiderTask {
  id: number
  name: string
  description?: string | null
  flow_data: SpiderFlowData
  schedule_enabled: boolean
  schedule_config: Record<string, any>
  recent_run_at?: string | null
  next_run_time?: string | null
  status: SpiderTaskStatus
  created_at?: string | null
  updated_at?: string | null
}

export interface SpiderTaskPayload {
  name: string
  description?: string
  flow_data: SpiderFlowData
  schedule_enabled?: boolean
  schedule_config?: Record<string, any>
}

export interface SpiderTaskUpdatePayload {
  name?: string
  description?: string
  flow_data?: SpiderFlowData
  schedule_enabled?: boolean
  schedule_config?: Record<string, any>
  status?: SpiderTaskStatus
}

export interface ExecutionLog {
  node_id: string
  node_type: string
  status: string
  message?: string | null
  result?: Record<string, unknown> | null
}

export interface NodeError {
  code?: string | null
  message?: string | null
  stack?: string | null
}

export interface NodeLogEntry {
  level: string
  message: string
  time: number
}

export interface NodeMetrics {
  duration_ms: number
  start_time: number
  end_time: number
}

export interface NodeResult {
  success: boolean
  data: any
  error: NodeError
  logs: NodeLogEntry[]
  raw: any
  metrics: NodeMetrics
}

export interface NodeExecutionState {
  status: string
  result?: NodeResult | null
}

export interface RunContext {
  run_id: string
  status: string
  nodes: Record<string, NodeExecutionState>
  order: string[]
  current: { node_id?: string | null }
  globals: Record<string, unknown>
}

export interface ExecutionResult {
  task_id: number
  status: string
  logs: ExecutionLog[]
  data: unknown[]
  error?: string | null
  context?: RunContext | null
}

export interface SpiderNodeMeta {
  type: string
  label: string
  icon: string
  color: string
  category: string
  description: string
  engine?: 'python' | 'js'
  code?: string
  fields?: SpiderNodeField[]
  defaults: Record<string, unknown>
}

export interface SpiderNodeCategory {
  key: string
  label: string
  icon: string
  description: string
}

export interface SpiderNodeField {
  key: string
  label: string
  component: 'input' | 'textarea' | 'number' | 'select' | 'switch'
  fieldType?: 'selector' | 'value' | 'config'
  help?: string
  multiple?: boolean
  placeholder?: string
  rows?: number
  min?: number
  max?: number
  options?: Array<{ label: string; value: string | number | boolean }>
  defaultValue?: unknown
}
