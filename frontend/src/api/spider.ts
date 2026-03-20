import axios from 'axios'
import type {
  ExecutionResult,
  SpiderFlowData,
  SpiderTask,
  SpiderTaskPayload,
  SpiderTaskUpdatePayload
} from '@/types/spider'

const spiderApi = axios.create({
  baseURL: '/spider-api',
  timeout: 20000
})

export function fetchSpiderTasks() {
  return spiderApi.get<SpiderTask[]>('/tasks').then((res) => res.data)
}

export function fetchSpiderTask(taskId: number) {
  return spiderApi.get<SpiderTask>(`/tasks/${taskId}`).then((res) => res.data)
}

export function createSpiderTask(payload: SpiderTaskPayload) {
  return spiderApi.post<SpiderTask>('/tasks', payload).then((res) => res.data)
}

export function updateSpiderTask(taskId: number, payload: SpiderTaskUpdatePayload) {
  return spiderApi.put<SpiderTask>(`/tasks/${taskId}`, payload).then((res) => res.data)
}

export function deleteSpiderTask(taskId: number) {
  return spiderApi.delete<{ message: string }>(`/tasks/${taskId}`).then((res) => res.data)
}

export function runSpiderTask(taskId: number) {
  return spiderApi.post<ExecutionResult>(`/tasks/${taskId}/run`).then((res) => res.data)
}

export function stopSpiderTask(taskId: number) {
  return spiderApi.post<{ message: string }>(`/tasks/${taskId}/stop`).then((res) => res.data)
}

export function createEmptyFlowData(): SpiderFlowData {
  return {
    nodes: [],
    edges: []
  }
}
