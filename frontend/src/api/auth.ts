/**
 * 认证相关API
 */

import request from '@/utils/request'
import type { User, LoginCredentials, RegisterData, AuthResponse } from '@/types/auth'

export const authApi = {
  /**
   * 用户登录
   */
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    const formData = new FormData()
    formData.append('username', credentials.phone)
    formData.append('password', credentials.password)

    const response = await request.post<AuthResponse>('/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    })

    return response.data
  },

  /**
   * 用户注册
   */
  async register(userData: RegisterData): Promise<AuthResponse> {
    const response = await request.post<AuthResponse>('/auth/register', userData)
    return response.data
  },

  /**
   * 获取当前用户信息
   */
  async getUserInfo(): Promise<User> {
    const response = await request.get<{ data: User }>('/users/me')
    return response.data.data
  },

  /**
   * 检查认证状态
   */
  async checkAuthStatus(): Promise<{ authenticated: boolean; user_id: number; phone: string; nickname: string | null }> {
    const response = await request.get('/users/check-auth')
    return response.data
  },

  /**
   * 更新用户信息
   */
  async updateUserInfo(userData: Partial<RegisterData>): Promise<User> {
    const response = await request.put<{ data: User }>('/users/me', userData)
    return response.data.data
  },
}