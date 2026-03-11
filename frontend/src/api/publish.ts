import request from '@/utils/request'

export interface PublishRecordItem {
  id: number
  fission_id: number
  temporary_id: string
  publish_note_id?: string
  status: number
  created_at: string
  title?: string
  images?: string
  content?: string
  advertiser_id?: string
  boluo_status?: number
  boluo_store_id?: string
  boluo_publish_time?: string
}

export interface PublishRecordListResponse {
  total: number
  items: PublishRecordItem[]
  page: number
  size: number
}

export interface PublishFolderItem {
  task_id: string
  real_task_id: string | null
  count: number
  success_count: number
  fail_count: number
  boluo_success_count?: number
  boluo_fail_count?: number
  latest_time: string
  cover?: string
  original_title?: string
  source_note_id?: string
}

export interface PublishFolderListResponse {
  total: number
  items: PublishFolderItem[]
  page: number
  size: number
}

export function listPublishFolders(page: number, size: number, keyword?: string) {
  return request.get<PublishFolderListResponse>('/publish-note/folders', {
    params: { page, size, keyword }
  })
}

export function listPublishRecords(page: number, size: number, taskId?: string | null) {
  return request.get<PublishRecordListResponse>('/publish-note/list', {
    params: { page, size, task_id: taskId }
  })
}

export function createPublishRecord(data: { 
  fission_id: number, 
  advertiser_id?: string,
  title?: string,
  content?: string,
  images?: string[]
}) {
  return request.post<{id: number, status: string}>('/publish-note/create', data)
}

export function updatePublishRecord(data: {
  fission_id: number, 
  temporary_id?: string, 
  advertiser_id?: string, 
  publish_note_id?: string,
  status?: number 
}) {
  return request.put<{id: number, status: string}>('/publish-note/update', data)
}

export function batchPublishBoluo(ids: number[], storeId: number) {
  return request.post<{
    success_count: number
    fail_count: number
    results: any[]
  }>('/publish-note/batch-boluo', { ids, storeId })
}

export function syncPublishStatus() {
  return request.post<{ synced_count: number }>('/publish-note/sync')
}
