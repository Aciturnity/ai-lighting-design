import request from '@/utils/request'

export interface FissionUploadBatchRequest {
  note_id: string
  image_urls: string[]
}

export interface FissionUploadResult {
  id: number
  note_id: string
  note_original_material_xhs_url_img: string
  note_original_material_37oss_url_img: string
  created_at: string
}

export interface FissionUploadResponse {
  items: FissionUploadResult[]
}

export function uploadOriginalMaterials(payload: FissionUploadBatchRequest) {
  return request.post<FissionUploadResponse>('/fission/upload', payload)
}

export interface NoteOriginalInfoItem {
  id: number
  note_id?: string
  note_original_material_xhs_url_img?: string
  note_original_material_37oss_url_img?: string
  created_at: string
  updated_at: string
  user_id?: number
}

export interface NoteGenerateItem {
  id: number
  note_original_info?: number
  note_generate_37oss_img_url?: string
  prompt?: string
  created_at: string
  updated_at: string
  user_id?: number
}

export interface NoteGenerateList {
  items: NoteGenerateItem[]
}

export function lookupOriginal(note_id: string, image_url: string) {
  return request.get<NoteOriginalInfoItem>('/fission/original/lookup', { params: { note_id, image_url } })
}

export function uploadGenerated(originalUrl: string, files: File[], originalId?: number) {
  const fd = new FormData()
  fd.append('original_url', originalUrl)
  for (const f of files) {
    fd.append('files', f)
  }
  if (typeof originalId === 'number') {
    fd.append('original_id', String(originalId))
  }
  return request.post<NoteGenerateList>('/fission/generate/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' }, timeout: 120000 })
}

export function listGenerated(originalId: number) {
  return request.get<NoteGenerateList>('/fission/generate/list', { params: { original_id: originalId } })
}

export function deleteGenerated(recordId: number) {
  return request.delete(`/fission/generate/${recordId}`)
}

export function uploadGeneratedByUrls(originalUrl: string, urls: string[], originalId?: number, prompt?: string, noteId?: string) {
  return request.post<NoteGenerateList>('/fission/generate/upload-urls', {
    original_url: originalUrl,
    urls,
    original_id: originalId,
    prompt,
    note_id: noteId,
  }, { timeout: 120000 })
}

export function updateOriginal(recordId: number, payload: { note_original_material_37oss_url_img?: string }) {
  return request.put<NoteOriginalInfoItem>(`/fission/${recordId}`, payload)
}

export interface NoteSummaryItem {
  id: number
  note_id: string
  title?: string
  desc?: string
  cover_image_url?: string
  author?: string
  images?: string[]
  stats?: Record<string, any>
  source_url?: string
  publish_time?: string
  original_count: number
  generated_count: number
  latest_time?: string
  status?: number
}

export interface NoteSummaryList {
  items: NoteSummaryItem[]
}

export function getNotes(options?: { 
  status?: number
}) {
  return request.get<NoteSummaryList>('/fission/notes', {
    params: options ?? {}
  })
}

export interface NoteOriginalUrlItem {
  original_id: number
  original_url: string
  generated_count: number
}

export interface NoteOriginalUrlList {
  items: NoteOriginalUrlItem[]
}

export function getOriginals(noteId: string) {
  return request.get<NoteOriginalUrlList>('/fission/generate/originals', { params: { note_id: noteId } })
}

export function uploadOriginalFile(noteId: string, file: File) {
  const fd = new FormData()
  fd.append('note_id', noteId)
  fd.append('file', file)
  return request.post<NoteOriginalUrlItem>('/fission/original/upload-file', fd, { headers: { 'Content-Type': 'multipart/form-data' }, timeout: 60000 })
}

export function deleteOriginal(originalId: number) {
  return request.delete(`/fission/original/${originalId}`)
}

export interface NoteCollectPayload {
  note_id: string
  title?: string
  desc?: string
  author?: string
  source_url?: string
  publish_time?: string
  tags?: string[]
  stats?: Record<string, any>
  cover_image_url?: string
  latest_collect_time?: string
  images?: string[]
}

export function collectNoteMeta(payload: NoteCollectPayload) {
  return request.post('/fission/notes/collect', payload)
}

export interface UpdateNoteStatusPayload {
  status: number
}

export function updateNoteStatus(recordId: number, payload: UpdateNoteStatusPayload) {
  return request.put(`/fission/notes/${recordId}/status`, payload)
}

export interface FissionNoteItem {
  id: number
  title?: string
  content?: string
  images: string[]
  created_at: string
  status?: number
  source_note_id: string
  source_note_title?: string
  task_id?: string
}

export interface FissionNoteList {
  items: FissionNoteItem[]
}

export function listFissionNotesByTask(taskId: string) {
  return request.get<FissionNoteList>(`/fission/notes/by-task/${taskId}`)
}


// ----------------------------------------------------------------------------
// 客户审核
// ----------------------------------------------------------------------------

export interface ReviewCreatePayload {
  note_ids: number[]
}

export function createReviewToken(payload: ReviewCreatePayload) {
  return request.post<{token: string}>('/fission/review/token', payload)
}

export function getReviewItems(token: string) {
  return request.get<{items: any[]}>('/fission/review/items', { params: { token } })
}

export function submitReview(payload: { token: string, note_id: number, approve_status: number, approve_suggest?: string }) {
  return request.post('/fission/review/submit', payload)
}

export function callModelApi(imageUrl: string, prompt: string, originalId?: number) {
  return request.post<NoteGenerateList>('/fission/model-call', {
    image_url: imageUrl,
    prompt: prompt,
    original_id: originalId
  }, { timeout: 180000 })
}
