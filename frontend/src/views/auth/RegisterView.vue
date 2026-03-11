<template>
  <div class="min-h-screen flex items-center justify-center px-4">
    <div class="w-full max-w-md">
      <!-- Logo区域 -->
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full mb-4">
          <el-icon class="text-white text-2xl"><Magic /></el-icon>
        </div>
        <h1 class="text-3xl font-bold text-white mb-2">创建账号</h1>
        <p class="text-blue-100">开启您的AI创作之旅</p>
      </div>

      <!-- 注册表单 -->
      <div class="glass-effect rounded-xl p-8 shadow-2xl">
        <el-form
          ref="registerFormRef"
          :model="registerForm"
          :rules="registerRules"
          size="large"
          @submit.prevent="handleRegister"
        >
          <!-- 手机号输入 -->
          <el-form-item prop="phone">
            <el-input
              v-model="registerForm.phone"
              placeholder="请输入手机号"
              prefix-icon="Phone"
              :maxlength="11"
              class="h-12"
            />
          </el-form-item>

          <!-- 昵称输入 -->
          <el-form-item prop="nickname">
            <el-input
              v-model="registerForm.nickname"
              placeholder="请输入昵称（可选）"
              prefix-icon="User"
              :maxlength="20"
              class="h-12"
            />
          </el-form-item>

          <!-- 密码输入 -->
          <el-form-item prop="password">
            <el-input
              v-model="registerForm.password"
              type="password"
              placeholder="请设置密码"
              prefix-icon="Lock"
              show-password
              class="h-12"
            />
          </el-form-item>

          <!-- 确认密码 -->
          <el-form-item prop="confirmPassword">
            <el-input
              v-model="registerForm.confirmPassword"
              type="password"
              placeholder="请确认密码"
              prefix-icon="Lock"
              show-password
              class="h-12"
              @keyup.enter="handleRegister"
            />
          </el-form-item>

          <!-- 注册按钮 -->
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="authStore.loading"
              @click="handleRegister"
              class="w-full h-12 text-base font-semibold btn-hover"
            >
              <span v-if="!authStore.loading">注册</span>
              <span v-else>注册中...</span>
            </el-button>
          </el-form-item>

          <!-- 登录链接 -->
          <div class="text-center pt-4 border-t border-gray-200">
            <span class="text-gray-600">已有账号？</span>
            <router-link
              to="/login"
              class="text-blue-600 hover:text-blue-700 font-medium ml-1"
            >
              立即登录
            </router-link>
          </div>
        </el-form>
      </div>

      <!-- 服务条款 -->
      <div class="mt-6 text-center text-blue-100 text-sm">
        <p>注册即表示您同意我们的</p>
        <div class="mt-2">
          <a href="#" class="text-white hover:underline">服务条款</a>
          <span class="mx-2">和</span>
          <a href="#" class="text-white hover:underline">隐私政策</a>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElForm } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { MagicStick, Phone, User, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()

// 表单引用
const registerFormRef = ref<FormInstance>()

// 注册表单数据
const registerForm = reactive({
  phone: '',
  nickname: '',
  password: '',
  confirmPassword: '',
})

// 密码确认验证
const validateConfirmPassword = (rule: any, value: string, callback: any) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

// 表单验证规则
const registerRules: FormRules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' },
  ],
  nickname: [
    { max: 20, message: '昵称长度不能超过20个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请设置密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' },
    { max: 128, message: '密码长度不能超过128位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' },
  ],
}

// 处理注册
const handleRegister = async () => {
  if (!registerFormRef.value) return

  try {
    const valid = await registerFormRef.value.validate()
    if (!valid) return

    const success = await authStore.register({
      phone: registerForm.phone,
      nickname: registerForm.nickname || undefined,
      password: registerForm.password,
    })

    if (success) {
      router.push('/materials')
    }
  } catch (error) {
    console.error('Register validation error:', error)
  }
}
</script>

<style scoped>
/* 注册页面样式 */
</style>