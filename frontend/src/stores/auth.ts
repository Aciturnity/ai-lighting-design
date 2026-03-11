import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { authApi } from '@/api/auth'
import type { User, LoginCredentials, RegisterData } from '@/types/auth'

export const useAuthStore = defineStore('auth', () => {
  // 状态
  const user = ref<User | null>(JSON.parse(localStorage.getItem('user') || 'null'))
  const token = ref<string | null>(localStorage.getItem('token'))
  const loading = ref(false)

  // 计算属性
  const isAuthenticated = computed(() => !!token.value && !!user.value)

  // 方法
  const setToken = (newToken: string) => {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  const clearToken = () => {
    token.value = null
    localStorage.removeItem('token')
  }

  const setUser = (userData: User) => {
    user.value = userData
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  const clearUser = () => {
    user.value = null
    localStorage.removeItem('user')
  }

  // 登录
  const login = async (credentials: LoginCredentials) => {
    try {
      loading.value = true
      const response = await authApi.login(credentials)

      if (response.token.access_token) {
        setToken(response.token.access_token)
        setUser(response.user)
        ElMessage.success('登录成功')
        return true
      }
      return false
    } catch (error: any) {
      console.error('Login error:', error)
      ElMessage.error(error.response?.data?.detail || '登录失败')
      return false
    } finally {
      loading.value = false
    }
  }

  // 注册
  const register = async (userData: RegisterData) => {
    try {
      loading.value = true
      const response = await authApi.register(userData)

      if (response.token.access_token) {
        setToken(response.token.access_token)
        setUser(response.user)
        ElMessage.success('注册成功')
        return true
      }
      return false
    } catch (error: any) {
      console.error('Register error:', error)
      ElMessage.error(error.response?.data?.detail || '注册失败')
      return false
    } finally {
      loading.value = false
    }
  }

  // 获取用户信息
  const fetchUserInfo = async () => {
    try {
      if (!token.value) return false

      const userInfo = await authApi.getUserInfo()
      setUser(userInfo)
      return true
    } catch (error: any) {
      console.error('Get user info error:', error)
      // 如果获取用户信息失败，可能token已过期，清除认证状态
      logout()
      return false
    }
  }

  // 退出登录
  const logout = () => {
    clearToken()
    clearUser()
    ElMessage.success('已退出登录')
  }

  // 检查认证状态
  const checkAuth = async () => {
    if (!token.value) return false
    return await fetchUserInfo()
  }

  // 初始化认证状态
  const initAuth = async () => {
    if (token.value) {
      await checkAuth()
    }
  }

  return {
    // 状态
    user,
    token,
    loading,

    // 计算属性
    isAuthenticated,

    // 方法
    login,
    register,
    logout,
    checkAuth,
    initAuth,
    fetchUserInfo
  }
})
