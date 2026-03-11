import { API_BASE_URL } from '@/config/env'
import request from '@/utils/request'

export function openTaskStream(taskId: string): EventSource {
  const url = `${API_BASE_URL}/tasks/${taskId}/stream`
  return new EventSource(url)
}

export function getTaskStatus(taskId: string) {
  return request.get(`/generate/task/${taskId}`)
}

