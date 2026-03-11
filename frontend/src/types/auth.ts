/**
 * 认证相关类型定义
 */

export interface User {
  id: number
  phone: string
  nickname: string | null
  avatar_url: string | null
  is_active: boolean
  is_superuser: boolean
  created_at: string
  updated_at: string
}

export interface LoginCredentials {
  phone: string
  password: string
}

export interface RegisterData {
  phone: string
  password: string
  nickname?: string
}

export interface AuthResponse {
  user: User
  token: {
    access_token: string
    token_type: string
    expires_in: number
  }
}

export interface CheckAuthResponse {
  authenticated: boolean
  user_id: number
  phone: string
  nickname: string | null
}