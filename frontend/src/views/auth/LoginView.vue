<template>
  <div class="min-h-screen flex items-center justify-center px-4">
    <div class="w-full max-w-md">
      <!-- Logo区域 -->
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-r from-amber-500 to-orange-600 rounded-full mb-4">
          <el-icon class="text-white text-2xl"><Sunny /></el-icon>
        </div>
        <h1 class="text-3xl font-bold text-white mb-2">智能灯光设计平台</h1>
        <p class="text-amber-100">AI驱动，照亮未来</p>
      </div>

      <!-- 登录表单 -->
      <div class="glass-effect rounded-xl p-8 shadow-2xl">
        <el-form
          ref="loginFormRef"
          :model="loginForm"
          :rules="loginRules"
          size="large"
          @submit.prevent="handleLogin"
        >
          <h2 class="text-2xl font-bold text-gray-800 mb-6 text-center">欢迎回来</h2>

          <!-- 手机号输入 -->
          <el-form-item prop="phone">
            <el-input
              v-model="loginForm.phone"
              placeholder="请输入手机号"
              prefix-icon="Phone"
              :maxlength="11"
              class="h-12"
            />
          </el-form-item>

          <!-- 密码输入 -->
          <el-form-item prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              prefix-icon="Lock"
              show-password
              class="h-12"
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <!-- 登录按钮 -->
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="authStore.loading"
              @click="handleLogin"
              class="w-full h-12 text-base font-semibold btn-hover"
            >
              <span v-if="!authStore.loading">登录</span>
              <span v-else>登录中...</span>
            </el-button>
          </el-form-item>

          <!-- 注册链接 -->
          <div class="text-center pt-4 border-t border-gray-200">
            <span class="text-gray-600">还没有账号？</span>
            <router-link
              to="/register"
              class="text-amber-600 hover:text-amber-700 font-medium ml-1"
            >
              立即注册
            </router-link>
          </div>
        </el-form>
      </div>

      <!-- 功能特色 -->
      <div class="mt-8 grid grid-cols-3 gap-4 text-center">
        <div class="text-white">
          <el-icon class="text-2xl mb-2 mx-auto"><Collection /></el-icon>
          <p class="text-sm">灯具库</p>
        </div>
        <div class="text-white">
          <el-icon class="text-2xl mb-2 mx-auto"><MagicStick /></el-icon>
          <p class="text-sm">智能推荐</p>
        </div>
        <div class="text-white">
          <el-icon class="text-2xl mb-2 mx-auto"><Document /></el-icon>
          <p class="text-sm">方案生成</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElForm, ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Sunny, Phone, Lock, Collection, MagicStick, Document } from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()

// 表单引用
const loginFormRef = ref<FormInstance>()

// 登录表单数据
const loginForm = reactive({
  phone: '',
  password: '',
})

// 表单验证规则
const loginRules: FormRules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' },
  ],
}

// 处理登录
const handleLogin = async () => {
  if (!loginFormRef.value) return

  try {
    const valid = await loginFormRef.value.validate()
    if (!valid) return

    const success = await authStore.login({
      phone: loginForm.phone,
      password: loginForm.password,
    })

    if (success) {
      router.push('/lighting/luminaires')
    }
  } catch (error) {
    console.error('Login validation error:', error)
  }
}
</script>

<style scoped>
/* 登录页面样式 */
</style>