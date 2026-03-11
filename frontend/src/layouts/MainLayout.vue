<template>
  <div class="min-h-screen bg-gray-50">
    <!-- 主容器 -->
    <div class="flex h-screen">
      <!-- 侧边栏 -->
      <aside
        :class="[
          'bg-white shadow-lg transition-all duration-300 z-10',
          isCollapsed ? 'w-16' : 'w-64'
        ]"
      >
        <!-- Logo区域 -->
        <div class="h-16 flex items-center justify-between px-4 border-b border-gray-200">
          <div v-if="!isCollapsed" class="flex items-center space-x-3">
            <div class="w-8 h-8 bg-gradient-to-r from-amber-500 to-orange-600 rounded-lg flex items-center justify-center">
              <el-icon class="text-white text-sm"><Sunny /></el-icon>
            </div>
            <span class="text-lg font-bold text-gray-800">灯光设计平台</span>
          </div>
          <div v-else class="flex items-center justify-center w-full">
            <div class="w-8 h-8 bg-gradient-to-r from-amber-500 to-orange-600 rounded-lg flex items-center justify-center">
              <el-icon class="text-white text-sm"><Sunny /></el-icon>
            </div>
          </div>
          <el-button
            :icon="isCollapsed ? Expand : Fold"
            text
            @click="toggleSidebar"
            class="text-gray-500 hover:text-gray-700"
          />
        </div>

        <!-- 导航菜单 -->
        <nav class="p-4">
          <el-menu
            :default-active="$route.path"
            :collapse="isCollapsed"
            class="border-none"
            router
          >
            <el-sub-menu index="lighting">
              <template #title>
                <el-icon><Sunny /></el-icon>
                <span>灯光设计</span>
              </template>

              <el-menu-item index="/lighting/luminaires">
                <el-icon><Collection /></el-icon>
                <span>灯具库</span>
              </el-menu-item>

              <el-menu-item index="/lighting/data">
                <el-icon><Download /></el-icon>
                <span>数据采集与处理</span>
              </el-menu-item>

              <el-menu-item index="/lighting/dashboard">
                <el-icon><DataAnalysis /></el-icon>
                <span>数据大屏</span>
              </el-menu-item>

              <el-menu-item index="/lighting/audit">
                <el-icon><Checked /></el-icon>
                <span>灯具方案审核</span>
              </el-menu-item>
            </el-sub-menu>

            <el-sub-menu index="recommend">
              <template #title>
                <el-icon><Search /></el-icon>
                <span>智能推荐</span>
              </template>

              <el-menu-item index="/lighting/design-proposal">
                <el-icon><Document /></el-icon>
                <span>设计方案生成</span>
              </el-menu-item>

              <el-menu-item index="/lighting/design">
                <el-icon><PictureFilled /></el-icon>
                <span>室内设计生成</span>
              </el-menu-item>
            </el-sub-menu>
          </el-menu>
        </nav>
      </aside>

      <!-- 主内容区域 -->
      <div class="flex-1 flex flex-col min-w-0">
        <!-- 顶部导航栏 -->
        <header class="h-16 bg-white shadow-sm border-b border-gray-200 flex items-center justify-between px-6">
          <div class="flex items-center space-x-4">
            <el-breadcrumb separator="/">
              <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
              <el-breadcrumb-item v-if="$route.meta.title">
                {{ $route.meta.title }}
              </el-breadcrumb-item>
            </el-breadcrumb>
          </div>

          <!-- 右侧用户区域 -->
          <div class="flex items-center space-x-4">
            <!-- 通知图标 -->
            <el-button :icon="Bell" text class="text-gray-600 hover:text-gray-800" />

            <!-- 用户头像下拉菜单 -->
            <el-dropdown @command="handleUserCommand">
              <div class="flex items-center space-x-3 cursor-pointer hover:bg-gray-100 rounded-lg px-3 py-2 -mx-3 transition-colors">
                <el-avatar
                  :size="36"
                  :src="authStore.user?.avatar_url"
                  :alt="authStore.user?.nickname || '用户'"
                >
                  <el-icon><User /></el-icon>
                </el-avatar>
                <div v-if="!isCollapsed" class="text-left">
                  <p class="text-sm font-medium text-gray-900">
                    {{ authStore.user?.nickname || `用户${authStore.user?.phone?.slice(-4)}` }}
                  </p>
                  <p class="text-xs text-gray-500">{{ authStore.user?.phone }}</p>
                </div>
                <el-icon class="text-gray-400"><ArrowDown /></el-icon>
              </div>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">
                    <el-icon><User /></el-icon>
                    个人中心
                  </el-dropdown-item>
                  <el-dropdown-item command="settings">
                    <el-icon><Setting /></el-icon>
                    账号设置
                  </el-dropdown-item>
                  <el-dropdown-item divided command="logout" class="text-red-600">
                    <el-icon><SwitchButton /></el-icon>
                    退出登录
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </header>

        <!-- 页面内容 -->
        <main class="flex-1 overflow-auto bg-gray-50">
          <router-view />
        </main>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessageBox } from 'element-plus'
import {
  MagicStick, Document, Picture, Edit, Fold, Expand, Bell, User,
  ArrowDown, Setting, SwitchButton, Sunny, Search, PictureFilled, List, Upload, Collection,
  Download, Checked, ShoppingCart, DataAnalysis
} from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()

// 侧边栏状态
const isCollapsed = ref(false)

// 切换侧边栏
const toggleSidebar = () => {
  isCollapsed.value = !isCollapsed.value
}

// 处理用户菜单命令
const handleUserCommand = async (command: string) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'settings':
      // 跳转到设置页面
      break
    case 'logout':
      try {
        await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning',
        })
        authStore.logout()
        router.push('/login')
      } catch {
        // 用户取消
      }
      break
  }
}
</script>

<style scoped>
/* 主布局样式 */
.el-menu {
  --el-menu-bg-color: transparent;
  --el-menu-text-color: #6b7280;
  --el-menu-hover-bg-color: #f3f4f6;
  --el-menu-active-color: #f59e0b;
}

.el-menu-item.is-active {
  background-color: #fffbeb;
  color: #f59e0b;
  border-right: 2px solid #f59e0b;
}
</style>
