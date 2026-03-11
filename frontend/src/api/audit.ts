import request from '@/utils/request'

export interface AuditScheme {
  id: number
  user_id: number
  name: string
  customer: string
  space_type: string
  area: number
  style?: string
  budget: number
  products: any[]
  status: string
  audit_comment?: string
  created_at: string
  updated_at: string
}

export interface AuditSchemeCreate {
  name: string
  customer: string
  space_type: string
  area: number
  style?: string
  budget: number
  products?: any[]
}

export interface AuditSchemeUpdate {
  name?: string
  customer?: string
  space_type?: string
  area?: number
  style?: string
  budget?: number
  products?: any[]
  status?: string
  audit_comment?: string
}

export interface AuditListResponse {
  items: AuditScheme[]
  total: number
}

export function getAuditSchemes(params?: { status?: string; keyword?: string; page?: number; page_size?: number }) {
  return request.get<AuditListResponse>('/audit/schemes', { params })
}

export function getAuditScheme(id: number) {
  return request.get<AuditScheme>(`/audit/schemes/${id}`)
}

export function createAuditScheme(data: AuditSchemeCreate) {
  return request.post<AuditScheme>('/audit/schemes', data)
}

export function updateAuditScheme(id: number, data: AuditSchemeUpdate) {
  return request.put<AuditScheme>(`/audit/schemes/${id}`, data)
}

export function approveScheme(id: number, comment?: string) {
  return request.post<AuditScheme>(`/audit/schemes/${id}/approve`, { comment })
}

export function rejectScheme(id: number, reason: string) {
  return request.post<AuditScheme>(`/audit/schemes/${id}/reject`, { reason })
}

export function deleteAuditScheme(id: number) {
  return request.delete(`/audit/schemes/${id}`)
}
