import axios from 'axios'
import type { SpiderNodeMeta } from '@/types/spider'

const pluginApi = axios.create({
  baseURL: '/spider-api',
  timeout: 20000
})

export function fetchPluginNodes() {
  return pluginApi.get<SpiderNodeMeta[]>('/plugins/nodes').then((res) => res.data)
}

export function createPluginNode(payload: SpiderNodeMeta) {
  return pluginApi.post<SpiderNodeMeta>('/plugins/nodes', payload).then((res) => res.data)
}

export function updatePluginNode(nodeType: string, payload: SpiderNodeMeta) {
  return pluginApi.put<SpiderNodeMeta>(`/plugins/nodes/${nodeType}`, payload).then((res) => res.data)
}

export function deletePluginNode(nodeType: string) {
  return pluginApi.delete<{ message: string }>(`/plugins/nodes/${nodeType}`).then((res) => res.data)
}

export function reloadPluginNodes() {
  return pluginApi.post<SpiderNodeMeta[]>('/plugins/nodes/reload').then((res) => res.data)
}

export function testPluginDatabase(payload: Record<string, unknown>) {
  return pluginApi.post<{ success: boolean; message: string; databaseAddress: string }>('/plugins/test-database', payload).then((res) => res.data)
}
