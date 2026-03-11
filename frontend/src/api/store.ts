import request from '@/utils/request'

export interface StoreInfo {
  id: number
  store_id: string
  store_name: string
  qrcode_url?: string
  service_type?: string
  created_at: string
}

export function createStore(data: {
  store_id: string
  store_name: string
  qrcode_url?: string
  service_type?: string
}) {
  return request.post<StoreInfo>('/stores/create', data)
}

export function listStores() {
  return request.get<StoreInfo[]>('/stores/list')
}

export function updateStore(data: {
  id: number
  store_id?: string
  store_name?: string
  qrcode_url?: string
  service_type?: string
}) {
  return request.put<StoreInfo>('/stores/update', data)
}

export function deleteStore(id: number) {
  return request.delete<{status: string}>('/stores/delete', {
    data: { id }
  })
}

export function uploadStoreQrcode(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post<{url: string}>('/stores/upload-qrcode', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}
