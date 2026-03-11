import request from '@/utils/request'

export interface FixtureParameters {
  power_w?: number
  flux_lm?: number
  cct_k?: number
  cri_ra?: number
  beam_angle?: number
}

export interface ScoreBreakdown {
  param_match: number
  semantic_similarity: number
  room_suitability: number
  brand_preference: number
  price_fit: number
  completeness: number
}

export interface FixtureItem {
  id: number
  product_model: string
  product_code?: string
  brand: string
  parameters: FixtureParameters
  image_url?: string
  source_folder?: string
}

export interface FixtureItemV2 extends FixtureItem {
  score?: number
  score_breakdown?: ScoreBreakdown
  match_reasons?: string[]
}

export interface FixtureSearchParams {
  query?: string
  min_power?: number
  max_power?: number
  min_flux?: number
  max_flux?: number
  min_cct?: number
  max_cct?: number
  min_cri?: number
  max_cri?: number
  brand?: string
  top_k?: number
  user_id?: number
}

export interface FixtureSearchResult {
  items: FixtureItem[]
  total: number
}

export interface FixtureRecommendRequest {
  user_requirement: string
  room_type?: string
  area_sqm?: number
  style_preference?: string
  budget_min?: number
  budget_max?: number
  top_k?: number
  user_id?: number
}

export interface FixtureRecommendResult {
  user_requirement: string
  room_type?: string
  area_sqm?: number
  fixtures: FixtureItem[]
  design_suggestion?: string
  total_count: number
  generated_at: string
}

export interface FixtureRecommendResultV2 {
  user_requirement: string
  room_type?: string
  area_sqm?: number
  fixtures: FixtureItemV2[]
  design_suggestion?: string
  total_count: number
  generated_at: string
  search_params?: Record<string, any>
}

export interface InteriorDesignRequest {
  user_requirement: string
  room_type?: string
  area_sqm?: number
  style_preference?: string
  selected_fixtures?: number[]
  reference_image_url?: string
  generate_recommendation?: boolean
}

export interface InteriorDesignResult {
  id?: number
  user_requirement: string
  room_type?: string
  area_sqm?: number
  style_preference?: string
  recommended_fixtures: FixtureItem[]
  design_suggestion?: string
  generated_image_url?: string
  status: string
  error_message?: string
  created_at?: string
}

export interface StatisticsResult {
  total_products: number
  total_brands: number
  milvus_connected: boolean
  embeddings_loaded: boolean
  llm_loaded: boolean
}

export interface StatisticsResultV2 extends StatisticsResult {
  cache_size: number
  room_standards_count: number
}

export interface BrandListResult {
  brands: string[]
}

export interface RoomLightingStandard {
  illuminance_range: [number, number]
  ugr_max: number
  cri_min: number
  cct_range: [number, number]
  lpd_max: number
  recommended_fixture_types: string[]
}

export interface RoomStandardsResult {
  standards: Record<string, RoomLightingStandard>
}

export interface UserPreferenceUpdate {
  user_id: number
  product_id: number
  room_type?: string
  style_preference?: string
}

export interface UserPreferenceResult {
  user_id: number
  preferred_brands: string[]
  preferred_styles: string[]
  price_range?: [number, number]
  frequent_room_types: string[]
}

export function getStatistics() {
  return request.get<StatisticsResultV2>('/lighting/statistics')
}

export function getStatisticsV1() {
  return request.get<StatisticsResult>('/lighting/statistics/v1')
}

export function getBrands() {
  return request.get<BrandListResult>('/lighting/brands')
}

export function getRoomStandards() {
  return request.get<RoomStandardsResult>('/lighting/room-standards')
}

export function searchFixtures(params: FixtureSearchParams) {
  return request.post<FixtureSearchResult>('/lighting/search', params)
}

export function getFixtureDetail(productId: number) {
  return request.get<FixtureItem>(`/lighting/product/${productId}`)
}

export function recommendFixtures(params: FixtureRecommendRequest) {
  return request.post<FixtureRecommendResultV2>('/lighting/recommend', params)
}

export function recommendFixturesV1(params: FixtureRecommendRequest) {
  return request.post<FixtureRecommendResult>('/lighting/recommend/v1', params)
}

export function recordUserPreference(data: UserPreferenceUpdate) {
  return request.post<{ success: boolean; message: string }>('/lighting/user-preference', data)
}

export function getUserPreference(userId: number) {
  return request.get<UserPreferenceResult>(`/lighting/user-preference/${userId}`)
}

export function generateInteriorDesign(params: InteriorDesignRequest) {
  return request.post<InteriorDesignResult>('/lighting/interior-design', params, { timeout: 180000 })
}

export function generateDesignImage(
  user_requirement: string,
  room_type?: string,
  fixture_ids?: number[],
  reference_image_url?: string
) {
  return request.post<{
    success: boolean
    image_url?: string
    fixtures: FixtureItem[]
    message: string
  }>('/lighting/generate-image', {
    user_requirement,
    room_type,
    fixture_ids,
    reference_image_url
  }, { timeout: 180000 })
}

export function doubaoDesignGenerate(
  user_requirement: string,
  reference_image_url: string,
  fixture_ids?: number[],
  room_type?: string,
  style_preference?: string
) {
  return request.post<{
    success: boolean
    data: {
      fixtures: FixtureItem[]
      generated_images: Array<{
        original_url: string
        oss_url?: string
        generated_at: string
      }>
      message: string
      error?: string
    }
  }>('/lighting/doubao-design', {
    user_requirement,
    reference_image_url,
    fixture_ids,
    room_type,
    style_preference
  }, { timeout: 180000 })
}

export const ROOM_TYPES = [
  { value: 'living_room', label: '客厅' },
  { value: 'bedroom', label: '卧室' },
  { value: 'office', label: '办公室' },
  { value: 'kitchen', label: '厨房' },
  { value: 'bathroom', label: '浴室' },
  { value: 'study', label: '书房' },
  { value: 'restaurant', label: '餐厅' },
  { value: 'retail', label: '零售店' },
  { value: 'warehouse', label: '仓库' },
  { value: 'corridor', label: '走廊' }
]

export const STYLE_PREFERENCES = [
  { value: 'modern', label: '现代简约' },
  { value: 'minimalist', label: '极简风格' },
  { value: 'nordic', label: '北欧风格' },
  { value: 'industrial', label: '工业风格' },
  { value: 'chinese', label: '中式风格' },
  { value: 'luxury', label: '轻奢风格' },
  { value: 'warm', label: '温馨风格' },
  { value: 'bright', label: '明亮风格' }
]

export const ROOM_STANDARD_LABELS: Record<string, string> = {
  illuminance_range: '照度范围',
  ugr_max: '最大UGR',
  cri_min: '最小显色指数',
  cct_range: '色温范围',
  lpd_max: '最大功率密度',
  recommended_fixture_types: '推荐灯具类型'
}

export interface DesignRegion {
  区域名称: string
  面积: number
  高度?: number
}

export interface DesignProposalRequest {
  名称?: string
  功能区域: DesignRegion[]
  需求: string[]
  top_k?: number
}

export interface DesignProposalResult {
  design_id: string
  user_requirement: Record<string, any>
  preliminary_design: Record<string, any>
  fixtures_by_region: Record<string, any[]>
  final_design: Record<string, any>
  total_budget: number
  generated_at: string
}

export function generateDesignProposal(params: DesignProposalRequest) {
  return request.post<DesignProposalResult>('/lighting/design-proposal', params, { timeout: 300000 })
}

export function generateDesignProposalRaw(requirement: Record<string, any>) {
  return request.post<DesignProposalResult>('/lighting/design-proposal/raw', requirement, { timeout: 300000 })
}

export interface DesignSchemeItem {
  id: string
  filename: string
  created_at: string
  region_count: number
  total_budget: number
  fixture_images?: string[]
}

export interface SaveDesignSchemeResult {
  success: boolean
  scheme_id: string
  filename: string
  message: string
}

export interface ListDesignSchemesResult {
  success: boolean
  schemes: DesignSchemeItem[]
}

export interface GetDesignSchemeResult {
  success: boolean
  data: {
    id: string
    user_id: number
    created_at: string
    final_design: Record<string, any>
  }
}

export function saveDesignScheme(finalDesign: Record<string, any>) {
  return request.post<SaveDesignSchemeResult>('/lighting/design-scheme/save', {
    final_design: finalDesign
  })
}

export function listDesignSchemes() {
  return request.get<ListDesignSchemesResult>('/lighting/design-scheme/list')
}

export function getDesignScheme(filename: string) {
  return request.get<GetDesignSchemeResult>(`/lighting/design-scheme/${filename}`)
}

export interface DownloadDesignImageResult {
  success: boolean
  filename: string
  filepath: string
  file_size: number
  message: string
}

export function downloadDesignImage(
  imageUrl: string,
  schemeId?: string,
  regionName?: string
) {
  return request.post<DownloadDesignImageResult>('/lighting/design-image/download', {
    image_url: imageUrl,
    scheme_id: schemeId,
    region_name: regionName
  })
}

export interface DesignImageItem {
  filename: string
  file_size: number
  created_at: string
  url: string
}

export interface ListDesignImagesResult {
  success: boolean
  images: DesignImageItem[]
}

export function listDesignImages() {
  return request.get<ListDesignImagesResult>('/lighting/design-image/list')
}

export interface GeneratePromptResult {
  success: boolean
  prompt: string
}

export function generateDoubaoPrompt(finalDesign: Record<string, any>) {
  return request.post<GeneratePromptResult>('/lighting/generate-prompt', {
    final_design: finalDesign
  })
}

export interface DoubaoImageGenerateResult {
  success: boolean
  image_url?: string
  model?: string
  created_at?: string
  message?: string
}

export function doubaoImageGenerate(
  prompt: string,
  imageUrl?: string,
  imageBase64?: string,
  size: string = "2K",
  watermark: boolean = true
) {
  return request.post<DoubaoImageGenerateResult>('/lighting/doubao/image-generate', {
    prompt,
    image_url: imageUrl,
    image_base64: imageBase64,
    size,
    watermark
  }, { timeout: 180000 })
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  images?: string[]
}

export interface DoubaoChatGenerateResult {
  success: boolean
  image_url?: string
  model?: string
  created_at?: string
  message?: string
}

export function doubaoChatGenerate(
  messages: ChatMessage[],
  images?: string[]
) {
  return request.post<DoubaoChatGenerateResult>('/lighting/doubao/chat-generate', {
    messages,
    images
  }, { timeout: 180000 })
}
