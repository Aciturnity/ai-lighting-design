<template>
  <div class="min-h-screen bg-[#f5f5f5] pb-20">
    <!-- Header -->
    <div class="bg-white shadow-sm sticky top-0 z-20">
      <div class="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div class="w-9 h-9 bg-red-500 rounded-full flex items-center justify-center text-white font-bold text-lg">
            红
          </div>
          <h1 class="font-bold text-gray-800 text-lg">内容审核中心</h1>
        </div>
        <div class="text-sm text-gray-500 bg-gray-100 px-3 py-1 rounded-full">
          待审核: <span class="font-bold text-gray-800">{{ pendingCount }}</span> / {{ items.length }}
        </div>
      </div>
    </div>

    <div class="max-w-6xl mx-auto px-4 mt-8">
      <!-- Loading / Error -->
      <div v-if="loading" class="py-40 text-center text-gray-400">
        <div class="animate-spin text-4xl mb-4 opacity-50">⟳</div>
        <p>正在加载笔记内容...</p>
      </div>
      
      <div v-else-if="error" class="py-20 text-center text-red-500 bg-white rounded-2xl shadow-sm mt-10">
        <el-icon class="text-4xl mb-2"><Warning /></el-icon>
        <p class="text-xl font-bold mb-2">无法访问</p>
        <p>{{ error }}</p>
      </div>

      <!-- Content List -->
      <div v-else class="space-y-12">
        <div v-if="items.length === 0" class="text-center py-40 text-gray-400 bg-white rounded-2xl shadow-sm">
          暂无审核内容
        </div>

        <div 
          v-for="(item, index) in items" 
          :key="item.id"
          class="bg-white rounded-[20px] shadow-sm border border-gray-100 overflow-hidden flex flex-col md:flex-row h-auto md:h-[600px] transition-all duration-300 hover:shadow-xl"
        >
          <!-- Left: Image Preview (Mobile: Top, Desktop: Left 60%) -->
          <div class="w-full md:w-[60%] h-[400px] md:h-full bg-black relative flex items-center justify-center group">
             <el-carousel 
               v-if="item.images && item.images.length > 0"
               :autoplay="false" 
               arrow="always"
               trigger="click"
               class="w-full h-full custom-carousel"
               indicator-position="none"
             >
               <el-carousel-item v-for="(img, idx) in item.images" :key="idx" class="flex items-center justify-center bg-black">
                 <el-image 
                    :src="img" 
                    class="w-full h-full opacity-95"
                    fit="contain"
                    :preview-src-list="item.images"
                    :initial-index="idx"
                    preview-teleported
                    hide-on-click-modal
                 />
               </el-carousel-item>
             </el-carousel>
             <div v-else class="text-gray-500 flex flex-col items-center">
               <el-icon class="text-4xl mb-2"><Picture /></el-icon>
               <span>无图片</span>
             </div>

             <!-- Image Counter -->
             <div class="absolute top-4 right-4 bg-black/50 text-white text-xs px-2 py-1 rounded-full backdrop-blur-sm">
               {{ item.images?.length || 0 }} 张图片
             </div>
          </div>

          <!-- Right: Content & Review (Mobile: Bottom, Desktop: Right 40%) -->
          <div class="w-full md:w-[40%] flex flex-col bg-white relative">
             <!-- User Info Header -->
             <div class="p-5 border-b border-gray-50 flex items-center justify-between flex-shrink-0">
                <div class="flex items-center gap-3">
                   <div class="w-9 h-9 bg-gray-200 rounded-full overflow-hidden">
                     <img src="https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png" class="w-full h-full object-cover" />
                   </div>
                   <span class="text-sm font-medium text-gray-600">预览账号</span>
                </div>
                <!-- Status Badge -->
                <div 
                  class="px-3 py-1 rounded-full text-xs font-bold transition-colors"
                  :class="getStatusBadgeClass(item.approve_status)"
                >
                  {{ getStatusText(item.approve_status) }}
                </div>
             </div>

             <!-- Scrollable Content -->
             <div class="flex-1 overflow-y-auto p-5 custom-scrollbar">
                <h1 class="text-lg font-bold text-gray-900 mb-3 leading-snug">{{ item.title || '无标题' }}</h1>
                <p class="text-gray-800 text-[15px] whitespace-pre-wrap leading-relaxed tracking-wide font-light">{{ item.content }}</p>
                
                <div class="mt-6 text-xs text-gray-300 flex items-center gap-2">
                   <span>刚刚发布</span>
                   <span>·</span>
                   <span>广东</span>
                </div>

                <!-- Tags Placeholder -->
                <div class="mt-4 flex flex-wrap gap-2">
                   <span v-for="i in 3" :key="i" class="text-blue-900 text-sm">#笔记话题{{ i }}</span>
                </div>
                
                <div class="h-20"></div> <!-- Spacer for footer -->
             </div>

             <!-- Review Footer (Fixed at bottom of right panel) -->
             <div class="p-4 border-t border-gray-100 bg-white/95 backdrop-blur-sm absolute bottom-0 left-0 right-0 z-10">
                <!-- Current Suggestion if Rejected -->
                <div v-if="item.approve_status === 2 && item.approve_suggest" class="mb-3 text-xs text-red-500 bg-red-50 p-2 rounded-lg border border-red-100">
                  <span class="font-bold">修改意见：</span> {{ item.approve_suggest }}
                </div>

                <div class="flex flex-col gap-3">
                   <div class="relative">
                     <el-input 
                       v-model="item.tempSuggest" 
                       placeholder="输入审核意见 (仅需修改时填写)..." 
                       class="custom-input"
                       :rows="4"
                       :autosize="{ minRows: 3, maxRows: 8 }"
                     />
                   </div>
                   <div class="flex gap-2">
                      <el-button 
                        class="flex-1 !rounded-full !border-gray-200 hover:!border-red-500 hover:!text-red-500 hover:!bg-red-50" 
                        plain 
                        :loading="item.submitting"
                        @click="handleAction(item, 2)"
                      >
                        <el-icon class="mr-1"><Close /></el-icon> 需修改
                      </el-button>
                      <el-button 
                        class="flex-1 !rounded-full !bg-red-500 !border-red-500 hover:!bg-red-600" 
                        type="danger"
                        :loading="item.submitting"
                        @click="handleAction(item, 1)"
                      >
                        <el-icon class="mr-1"><Check /></el-icon> 通过
                      </el-button>
                   </div>
                </div>
             </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { getReviewItems, submitReview } from '@/api/fission'
import { ElMessage } from 'element-plus'
import { Check, Close, Warning, Picture } from '@element-plus/icons-vue'

const route = useRoute()
const token = route.query.token as string

const loading = ref(true)
const error = ref('')
const items = ref<any[]>([])

const pendingCount = computed(() => items.value.filter(i => i.approve_status === 0).length)

const loadData = async () => {
  if (!token) {
    error.value = '链接无效或已过期'
    loading.value = false
    return
  }
  try {
    const res = await getReviewItems(token)
    items.value = (res.data.items || []).map(i => ({
      ...i,
      tempSuggest: i.approve_suggest || '',
      submitting: false
    }))
  } catch (e) {
    error.value = '无法加载数据，链接可能已失效'
  } finally {
    loading.value = false
  }
}

const handleAction = async (item: any, status: number) => {
  if (status === 2 && !item.tempSuggest) {
    
  }

  item.submitting = true
  try {
    await submitReview({
      token,
      note_id: item.id,
      approve_status: status,
      approve_suggest: item.tempSuggest
    })
    
    item.approve_status = status
    item.approve_suggest = item.tempSuggest
    ElMessage.success(status === 1 ? '已通过' : '已提交修改意见')
  } catch (e) {
    ElMessage.error('提交失败')
  } finally {
    item.submitting = false
  }
}

const getStatusText = (s: number) => {
  if (s === 1) return '已通过'
  if (s === 2) return '需修改'
  return '待审核'
}

const getStatusBadgeClass = (s: number) => {
  if (s === 1) return 'bg-green-100 text-green-600'
  if (s === 2) return 'bg-red-100 text-red-600'
  return 'bg-gray-100 text-gray-500'
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.custom-scrollbar::-webkit-scrollbar {
    width: 4px;
}
.custom-scrollbar::-webkit-scrollbar-thumb {
    background: #e5e7eb;
    border-radius: 4px;
}
.custom-scrollbar::-webkit-scrollbar-track {
    background: transparent;
}

/* Customize Element UI Carousel */
:deep(.el-carousel__container) {
  height: 100% !important;
}
:deep(.el-carousel__button) {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
:deep(.el-carousel__arrow) {
  background-color: rgba(255,255,255,0.2);
  backdrop-filter: blur(4px);
}
:deep(.el-carousel__arrow:hover) {
  background-color: rgba(255,255,255,0.4);
}
</style>
