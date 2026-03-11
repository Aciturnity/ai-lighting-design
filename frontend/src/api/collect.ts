import request from '@/utils/request'

export interface DirectoryInfo {
  name: string
  path: string
  is_dir: boolean
  size?: number
}

export interface DirectoryListResponse {
  current_path: string
  parent_path: string | null
  directories: DirectoryInfo[]
}

export interface SpiderConfig {
  source_url?: string
  brand?: string
  max_pages?: number
  content_types?: string[]
  output_dir?: string
}

export interface PdfConfig {
  pdf_dir?: string
  output_dir?: string
  api_token?: string
  options?: string[]
  language?: string
}

export interface ExtractConfig {
  md_dir?: string
  output_dir?: string
  model?: string
  api_key?: string
  api_base?: string
  fields?: string[]
}

export interface ClassifyConfig {
  image_dir?: string
  output_dir?: string
  model?: string
  confidence_threshold?: number
}

export interface SpiderStatus {
  total_products: number
  current_page: number
  success_count: number
  fail_count: number
  progress: number
}

export interface PdfStatus {
  total_files: number
  processed: number
  success: number
  failed: number
  progress: number
  current_file: string
}

export interface ExtractStatus {
  total_files: number
  processed: number
  success: number
  failed: number
  progress: number
}

export interface ClassifyStatus {
  total_images: number
  processed: number
  product_images: number
  curve_images: number
  progress: number
}

export interface CollectStatus {
  spider_running: boolean
  pdf_running: boolean
  extract_running: boolean
  classify_running: boolean
  spider: SpiderStatus
  pdf: PdfStatus
  extract: ExtractStatus
  classify: ClassifyStatus
}

export interface CollectLog {
  time: string
  message: string
  type: string
}

export interface CollectResult {
  status: CollectStatus
  logs: CollectLog[]
}

export function getCollectStatus() {
  return request.get<CollectResult>('/collect/status')
}

export function startSpider(config: SpiderConfig) {
  return request.post<{ success: boolean; message: string }>('/collect/spider/start', config)
}

export function stopSpider() {
  return request.post<{ success: boolean; message: string }>('/collect/spider/stop')
}

export function startPdfParse(config: PdfConfig) {
  return request.post<{ success: boolean; message: string }>('/collect/pdf/start', config)
}

export function stopPdfParse() {
  return request.post<{ success: boolean; message: string }>('/collect/pdf/stop')
}

export function startExtract(config: ExtractConfig) {
  return request.post<{ success: boolean; message: string }>('/collect/extract/start', config)
}

export function stopExtract() {
  return request.post<{ success: boolean; message: string }>('/collect/extract/stop')
}

export function startClassify(config: ClassifyConfig) {
  return request.post<{ success: boolean; message: string }>('/collect/classify/start', config)
}

export function stopClassify() {
  return request.post<{ success: boolean; message: string }>('/collect/classify/stop')
}

export function clearCollectLogs() {
  return request.delete<{ success: boolean; message: string }>('/collect/logs')
}

export function browseDirectory(path: string = '') {
  return request.get<DirectoryListResponse>('/collect/browse', { params: { path } })
}
