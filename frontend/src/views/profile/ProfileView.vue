<template>
  <div class="h-full flex items-center justify-center">
    <div class="text-center">
      <el-icon class="text-6xl text-gray-300 mb-4"><User /></el-icon>
      <h2 class="text-2xl font-bold text-gray-800 mb-2">个人中心</h2>
      <p class="text-gray-600 mb-6">功能开发中，敬请期待...</p>
      <el-button type="primary" @click="$router.push('/')">
        返回首页
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { User } from '@element-plus/icons-vue'
</script>