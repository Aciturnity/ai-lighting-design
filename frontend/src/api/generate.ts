import request from '@/utils/request'
import axios from 'axios'

export interface ImitationItem {
  id: number
  url: string
}

export interface OriginalItem {
  id: number
  url: string
  imitations: ImitationItem[]
}

export interface NoteMatrixItem {
  note_id: string
  title?: string
  content?: string
  cover?: string
  originals: OriginalItem[]
}

export interface NoteMatrixResponse {
  items: NoteMatrixItem[]
}

export interface GenerateConfig {
  keywords: string
  negativeWords?: string
  limit: number
  style: string
}

export interface MatrixRowInput {
  original_id: number
  selected_imitations: number[]
}

export interface GenerateTaskRequest {
  source_note_id: string
  source_title?: string
  source_content?: string
  config: GenerateConfig
  matrix: MatrixRowInput[]
}

export interface GenerateResultItem {
  id: number
  title: string
  content: string
  images: string[]
  created_at: string
}

export interface TaskCreateResponse {
  task_id: string
  message: string
}

export function listNoteMatrix(noteId?: string) {
  return request.get<NoteMatrixResponse>('/generate/matrix/list', {
    params: { note_id: noteId }
  })
}

export function createGenerateTask(data: GenerateTaskRequest) {
  return request.post<TaskCreateResponse>('/generate/create', data)
}

export interface AdImageItem {
  url: string
  width: number
  height: number
}

export interface AdMaterialContent {
  title: string
  desc: string
}

export interface AdMaterialNoteSaveResponse {
  code?: number
  message?: string
  data?: any
  success?: boolean
}

async function getOssImageSize(url: string): Promise<{ width: number; height: number }> {
  try {
    const resp = await request.get('/fission/oss-image-info', { params: { url } })
    const { width, height } = resp.data || {}
    return { width: width || 0, height: height || 0 }
  } catch {
    return { width: 0, height: 0 }
  }
}

export async function saveAdMaterialNote(
  advertiserId: number | string,
  images: string[],
  title: string,
  desc: string,
  tagList?: string[]
): Promise<AdMaterialNoteSaveResponse> {

    // 并发获取所有图片尺寸
    const imageSizePromises = images.map(url => 
      getOssImageSize(url).catch(() => ({ width: 0, height: 0 }))
    );
    
    const imageSizeResults = await Promise.all(imageSizePromises);
    
    // 构建图片列表
    const imageList: AdImageItem[] = images.map((url, index) => ({
      url,
      width: imageSizeResults[index].width,
      height: imageSizeResults[index].height
    }));

    const payload = {
      type: 1,
      advertiserId,
      userType: 1,
      imageList,
      content: { title, desc },
      ...(tagList && tagList.length > 0 ? { tagList } : {})
    };

  const resp = await request.post('/fission/ad-material-note/save', payload);
  return resp.data as AdMaterialNoteSaveResponse;
}

export interface UpdateImagesResponse {
  images: string[]
}

export interface UploadImagesResponse {
  images: string[]
  added: string[]
}

export function uploadFissionNoteImages(recordId: number, files: File[]): Promise<{ data: UploadImagesResponse }> {
  const form = new FormData()
  files.forEach(f => form.append('files', f))
  return request.post<UploadImagesResponse>(`/generate/fission-note/${recordId}/images/upload`, form, { headers: { 'Content-Type': 'multipart/form-data' } })
}

export function updateFissionNoteImages(recordId: number, images: string[]): Promise<{ data: UpdateImagesResponse }> {
  return request.put<UpdateImagesResponse>(`/generate/fission-note/${recordId}/images`, { images })
}
