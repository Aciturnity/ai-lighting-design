<template>
  <div class="flex h-[calc(100vh-64px)] overflow-hidden bg-white">
    <!-- 左侧：任务列表 -->
    <div class="w-1/4 min-w-[300px] border-r border-gray-200 flex flex-col bg-gray-50">
      <div class="p-4 border-b border-gray-200 bg-white">
        <h2 class="text-lg font-bold text-gray-800">任务列表</h2>
        <p class="text-xs text-gray-500 mt-1">实时监控多任务进度</p>
      </div>
      <div class="flex-1 overflow-y-auto p-4 space-y-4">
        <div 
          v-for="task in taskList" 
          :key="task.taskId"
          class="bg-white rounded-lg shadow-sm border p-3 cursor-pointer transition-all hover:shadow-md relative group"
          :class="activeTaskId === task.taskId ? 'border-blue-500 ring-1 ring-blue-500 bg-blue-50/10' : 'border-gray-200 hover:border-blue-300'"
          @click="switchTask(task)"
        >
          <!-- 任务头部：原笔记信息 -->
          <div class="flex gap-3 mb-3">
             <div class="w-16 h-16 flex-shrink-0 bg-gray-100 rounded overflow-hidden border border-gray-100" @click.stop>
                <el-image 
                  :src="task.sourceNoteCover" 
                  class="w-full h-full" 
                  fit="cover"
                  :preview-src-list="[task.sourceNoteCover]"
                  preview-teleported
                  hide-on-click-modal
                />
             </div>
             <div class="flex-1 min-w-0 flex flex-col justify-between">
               <div>
                 <h3 class="font-bold text-gray-800 line-clamp-1 text-sm" :title="task.sourceNoteTitle">{{ task.sourceNoteTitle || '无标题' }}</h3>
                 <div class="text-xs text-gray-400 mt-0.5 font-mono">Task ID: {{ task.taskId.slice(0, 18) }}</div>
               </div>
               <div class="flex justify-between items-end">
                 <el-tag size="small" :type="getTaskStatusType(task.taskId)" effect="plain">
                    {{ getTaskStatusText(task.taskId) }}
                 </el-tag>
               </div>
             </div>
          </div>
          
          <!-- 删除按钮 -->
          <div class="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity">
            <el-popconfirm title="确定移除该任务记录吗？" @confirm="removeTask(task)">
              <template #reference>
                <div class="p-1 text-gray-400 hover:text-red-500 cursor-pointer" @click.stop>
                  <el-icon><Delete /></el-icon>
                </div>
              </template>
            </el-popconfirm>
          </div>
          
          <!-- 任务进度条 -->
          <div class="bg-gray-50 rounded p-2 border border-gray-100">
            <div class="flex justify-between text-xs text-gray-500 mb-1">
               <span class="truncate max-w-[120px]" :title="getTaskMessage(task.taskId)">{{ getTaskMessage(task.taskId) }}</span>
               <span class="font-mono">{{ getTaskProgress(task.taskId) }}%</span>
            </div>
            <el-progress 
              :percentage="getTaskProgress(task.taskId)" 
              :status="getTaskProgressStatus(task.taskId)"
              :stroke-width="6" 
              :show-text="false"
              striped 
              striped-flow 
              :duration="10"
            />
          </div>
        </div>
        
        <div v-if="taskList.length === 0" class="text-center py-10 text-gray-400 text-sm flex flex-col items-center">
          <el-icon class="text-4xl mb-2 opacity-20"><Collection /></el-icon>
          <p>暂无任务</p>
          <p class="text-xs mt-1">请前往生成页面提交</p>
        </div>
      </div>
    </div>

    <!-- 中间：仿写笔记列表 (实时刷新) -->
    <div class="w-1/4 min-w-[300px] border-r border-gray-200 flex flex-col bg-white">
      <div class="p-4 border-b border-gray-200 flex justify-between items-center sticky top-0 bg-white z-10">
        <h2 class="text-lg font-bold text-gray-800">
          生成结果 
          <span v-if="resultCountLabel" class="text-sm font-normal text-gray-500 ml-2">{{ resultCountLabel }}</span>
        </h2>
        <div class="flex gap-3 items-center">
          <el-tag v-if="isStreaming" type="success" effect="dark" size="small" class="animate-pulse">实时接收中</el-tag>
          <el-tag v-else-if="activeTaskId" type="info" size="small">已就绪</el-tag>
          <el-checkbox :model-value="selectAllChecked"  @change="toggleSelectAll" :disabled="!activeTaskId">全选</el-checkbox>
        </div>
      </div>

      <div class="flex-1 overflow-y-auto p-4 space-y-3 relative" ref="listContainer">
        <div v-if="!activeTaskId" class="absolute inset-0 flex flex-col items-center justify-center text-gray-400 bg-white z-10">
           <p>请从左侧选择一个笔记</p>
        </div>
        
        <el-empty v-else-if="fissionList.length === 0" description="等待生成数据..." />
        
        <transition-group name="list">
          <div 
            v-for="(item, index) in fissionList" 
            :key="item.id || index"
            class="flex gap-4 p-3 rounded-xl border cursor-pointer transition-all hover:shadow-md relative"
            :class="currentNote?.id === item.id ? 'border-blue-500 bg-blue-50 ring-1 ring-blue-500' : 'border-gray-200 bg-white hover:border-blue-300'"
            @click="selectNote(item)"
          >
            <!-- 审核状态角标 -->
            <div v-if="item.approve_status === 1" class="absolute top-0 left-0 z-20 w-12 h-12 overflow-hidden rounded-tl-xl pointer-events-none">
              <div class="absolute top-0 left-0 w-full h-full bg-green-500 shadow-sm" style="clip-path: polygon(0 0, 100% 0, 0 100%);"></div>
              <span class="absolute top-2 left-1 text-white text-[10px] font-bold transform -rotate-45 tracking-wider">通过</span>
            </div>
            <el-tooltip v-else-if="item.approve_status === 2" :content="item.approve_suggest || '需修改'" placement="top">
              <div class="absolute top-0 left-0 z-20 w-12 h-12 overflow-hidden rounded-tl-xl cursor-help">
                <div class="absolute top-0 left-0 w-full h-full bg-red-500 shadow-sm" style="clip-path: polygon(0 0, 100% 0, 0 100%);"></div>
                <span class="absolute top-2 left-1 text-white text-[10px] font-bold transform -rotate-45 tracking-wider">修改</span>
              </div>
            </el-tooltip>

            <div class="flex items-center justify-center w-8" @click.stop>
              <el-checkbox 
                :model-value="selectedIds.includes(item.id)"
                @change="() => toggleSelected(item)"
              />
            </div>
            <div class="w-24 h-24 flex-shrink-0 bg-gray-100 rounded-lg overflow-hidden relative border border-gray-200" @click.stop>
              <el-image 
                v-if="item.images && item.images.length > 0" 
                :src="(currentNote?.id === item.id ? (currentNote.images?.[0] || item.images?.[0]) : item.images?.[0])" 
                class="w-full h-full"
                fit="cover"
                :preview-src-list="currentNote?.id === item.id ? currentNote.images : item.images"
                preview-teleported
                hide-on-click-modal
              />
              <div v-else class="w-full h-full flex items-center justify-center text-gray-300">
                <el-icon><Picture /></el-icon>
              </div>
              <div class="absolute bottom-0 right-0 bg-black/50 text-white text-xs px-1.5 py-0.5 rounded-tl-md">
                {{ item.images?.length || 0 }}图
              </div>
            </div>
            
            <div class="flex-1 min-w-0 flex flex-col justify-between py-1">
              <div>
                <h3 class="font-bold text-gray-800 line-clamp-1 mb-1">{{ item.title }}</h3>
                <p class="text-sm text-gray-500 line-clamp-2">{{ item.content }}</p>
              </div>
              <div class="flex justify-between items-center mt-2">
                <span v-if="item.id" class="text-xs text-gray-400">ID: {{ item.id }}</span>
                <div class="flex gap-1">
                   <!-- <el-tag size="small" :type="item.status === 1 ? 'success' : 'info'">
                     {{ item.status === 1 ? '已发布' : '待发布' }}
                   </el-tag> -->
                </div>
              </div>
            </div>
          </div>
        </transition-group>
      </div>
    </div>

    <!-- 右侧：编辑与上传 -->
    <div class="flex-1 min-w-[350px] flex flex-col bg-gray-50">
      <div v-if="currentNote" class="h-full flex flex-col">
        <div class="p-4 border-b border-gray-200 bg-white shadow-sm z-10 flex items-center justify-between">
          <h2 class="text-lg font-bold text-gray-800">编辑素材</h2>
          <div class="flex gap-2">
            <el-button 
              type="primary" 
              plain
              size="Default" 
              class="!rounded-xl" 
              :disabled="selectedIds.length === 0"
              :loading="isCreatingReview"
              @click="handleCreateReview"
            >
              <el-icon class="mr-1"><Share /></el-icon> 审核链接
            </el-button>
            <el-button 
              type="warning" 
              size="Default" 
              class="w-32 !rounded-xl" 
              :disabled="selectedIds.length === 0"
              :loading="isZipDownloading"
              @click="handleBulkDownload"
            >笔记下载</el-button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto p-4 space-y-6">
          <!-- 图片拖拽排序 -->
          <div class="bg-white p-4 rounded-xl shadow-sm border border-gray-200">
            <div class="flex justify-between items-center mb-3">
              <label class="text-sm font-bold text-gray-700">图片顺序 (拖拽调整)、支持上传本地图片</label>
              <span class="text-xs text-gray-400">共 {{ currentNote.images.length }} 张</span>
            </div>
            
            <draggable 
              v-model="currentNote.images" 
              item-key="self"
              class="flex gap-2 overflow-x-auto pb-2 scrollbar-hide"
              ghost-class="opacity-50"
              @change="onDragChange"
            >
              <template #item="{ element, index }">
                <div class="relative w-20 h-20 flex-shrink-0 cursor-move group rounded-lg overflow-hidden border border-gray-200">
                  <img :src="element" class="w-full h-full object-cover" />
                  <div class="absolute top-0 left-0 bg-black/60 text-white text-xs w-5 h-5 flex items-center justify-center rounded-br-lg">
                    {{ index + 1 }}
                  </div>
                  <div class="absolute inset-0 bg-black/0 group-hover:bg-black/10 transition-colors"></div>
                  <button class="absolute top-1 right-1 opacity-0 group-hover:opacity-100 bg-white/80 hover:bg-white text-gray-700 p-1 rounded" @click.stop="removeImage(index)">
                    <el-icon class="text-xs"><Delete /></el-icon>
                  </button>
                </div>
              </template>
              <template #footer>
                <el-upload
                  drag
                  multiple
                  :show-file-list="false"
                  :auto-upload="false"
                  accept="image/*"
                  :on-change="handleUploadChange"
                  class="w-20 h-20 flex-shrink-0 rounded-lg border border-dashed border-gray-300 flex items-center justify-center cursor-pointer bg-white hover:border-blue-400"
                >
                  <el-icon class="text-gray-400"><Plus /></el-icon>
                </el-upload>
              </template>
            </draggable>
          </div>

          <!-- 标题编辑 -->
          <div class="bg-white p-4 rounded-xl shadow-sm border border-gray-200">
            <label class="block text-sm font-bold text-gray-700 mb-2">笔记标题</label>
            <el-input 
              v-model="currentNote.title" 
              placeholder="请输入标题" 
              maxlength="20"
              show-word-limit
            />
          </div>

          <!-- 正文编辑 -->
          <div class="bg-white p-4 rounded-xl shadow-sm border border-gray-200">
            <label class="block text-sm font-bold text-gray-700 mb-2">笔记正文</label>
            <el-input 
              v-model="currentNote.content" 
              type="textarea" 
              :rows="16" 
              placeholder="请输入正文内容"
              maxlength="1000"
              show-word-limit
            />
          </div>
          
        </div>

        <!-- 底部操作栏 -->
        <div class="p-4 border-t border-gray-200 bg-white flex justify-end items-center shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.05)]">
           <el-button 
             type="primary" 
             size="large" 
             class="w-32 !rounded-xl" 
             :loading="isUploading"
             @click="handleUpload"
           >
             {{ isUploading ? '保存中...' : '保存结果' }}
           </el-button>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-else class="h-full flex flex-col items-center justify-center text-gray-400 bg-gray-50">
        <el-icon class="text-6xl mb-4"><Edit /></el-icon>
        <p>请从中间列表选择一条笔记</p>
        <p class="text-sm mt-2">生成结果将实时出现在列表中</p>
      </div>
    </div>

    <!-- 审核链接弹窗 -->
    <el-dialog 
      v-model="reviewDialogVisible" 
      title=" "
      width="480px"
      align-center
      class="rounded-2xl"
      :show-close="true"
    >
      <div class="flex flex-col items-center text-center px-4 pb-6">
        <div class="w-16 h-16 bg-blue-50 text-blue-500 rounded-full flex items-center justify-center mb-4 text-2xl">
          <el-icon><Share /></el-icon>
        </div>
        <h3 class="text-xl font-bold text-gray-800 mb-2">审核链接已生成</h3>
        <p class="text-sm text-gray-500 mb-6 leading-relaxed">
          链接有效期为 7 天。客户无需登录即可访问，<br/>
          可对选中的 <span class="text-blue-600 font-bold">{{ selectedIds.length }}</span> 条笔记进行预览和审核。
        </p>
        
        <div class="w-full bg-gray-50 p-3 rounded-xl border border-gray-100 flex items-center gap-3 mb-6">
          <div class="flex-1 text-left truncate text-xs text-gray-500 font-mono px-2 select-all">
            {{ reviewLink }}
          </div>
          <el-button type="primary" size="small" @click="copyLink" class="!rounded-lg flex-shrink-0">
            复制链接
          </el-button>
        </div>
        
        <div class="text-xs text-gray-400">
          提示：发送前请确保已检查笔记内容无误
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, computed, watch, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Picture, Edit, User, Delete, Plus, Collection, Share } from '@element-plus/icons-vue'
import draggable from 'vuedraggable'
import { openTaskStream } from '@/api/tasks'
import { useTaskStore, type TaskItem } from '@/stores/task'
import { listFissionNotesByTask, createReviewToken } from '@/api/fission'
import { saveAdMaterialNote, uploadFissionNoteImages, updateFissionNoteImages } from '@/api/generate'
import { createPublishRecord } from '@/api/publish'
import { downloadNotesZip } from '@/api/audit'

// Store
const taskStore = useTaskStore()
const taskList = computed(() => taskStore.taskList)

// 状态管理
const activeTaskId = ref('')
const activeTask = computed(() => taskList.value.find(t => t.taskId === activeTaskId.value))
const fissionList = ref<any[]>([])
const currentNote = ref<any>(null)
const selectedIds = ref<number[]>([])

const isUploading = ref(false)
const isZipDownloading = ref(false)
const isImageUploading = ref(false)

// 多任务运行时状态
interface TaskRuntimeState {
  status: string // STARTED, PROGRESS, SUCCESS, FAILURE, PENDING
  progress: number
  message: string
  eventSource?: EventSource
  total: number
  current: number
}
const taskStates = reactive<Record<string, TaskRuntimeState>>({})

// 辅助函数：获取任务状态
const getTaskState = (tid: string) => taskStates[tid] || { status: 'PENDING', progress: 0, message: '等待中', total: 0, current: 0 }
const getTaskProgress = (tid: string) => getTaskState(tid).progress
const getTaskMessage = (tid: string) => getTaskState(tid).message

const getTaskStatusText = (tid: string) => {
   const s = getTaskState(tid).status
   const map: any = { 
     'STARTED': '已开始', 
     'PROGRESS': '生成中', 
     'SUCCESS': '已完成', 
     'FAILURE': '失败', 
     'PENDING': '等待中',
     'FINISHED': '已完成',
     'REVOKED': '已取消'
   }
   return map[s] || s
}

const getTaskStatusType = (tid: string) => {
  const s = getTaskState(tid).status
  if (s === 'SUCCESS' || s === 'FINISHED') return 'success'
  if (s === 'FAILURE') return 'danger'
  if (s === 'PROGRESS' || s === 'STARTED') return 'primary'
  return 'info'
}

const getTaskProgressStatus = (tid: string) => {
  const s = getTaskState(tid).status
  if (s === 'FAILURE') return 'exception'
  if (s === 'SUCCESS' || s === 'FINISHED') return 'success'
  return ''
}

// 计算属性
const isStreaming = computed(() => {
  if (!activeTaskId.value) return false
  const s = getTaskState(activeTaskId.value).status
  return s === 'STARTED' || s === 'PROGRESS'
})

const resultCountLabel = computed(() => {
  if (!activeTaskId.value) return ''
  const state = getTaskState(activeTaskId.value)
  const total = state.total || fissionList.value.length
  return `(${fissionList.value.length} / ${total})`
})

const selectAllChecked = computed(() => {
  const ids = fissionList.value.filter((i: any) => i?.id).map((i: any) => i.id)
  return ids.length > 0 && selectedIds.value.length === ids.length
})

// const canBulkDownload = computed(() => {
//   if (!activeTaskId.value) return false
//   const state = getTaskState(activeTaskId.value)
//   const isFinished = state.status === 'SUCCESS' || state.status === 'FINISHED'
//   return isFinished && (fissionList.value.length > 0) && selectedIds.value.length > 0
// })

// 审核链接相关
const reviewDialogVisible = ref(false)
const reviewLink = ref('')
const isCreatingReview = ref(false)

const handleCreateReview = async () => {
  if (selectedIds.value.length === 0) {
    ElMessage.warning('请先选择要分享的笔记')
    return
  }
  
  isCreatingReview.value = true
  try {
    const res = await createReviewToken({ note_ids: selectedIds.value })
    const origin = window.location.origin
    reviewLink.value = `${origin}/review?token=${res.data.token}`
    reviewDialogVisible.value = true
  } catch(e) {
    ElMessage.error('生成链接失败')
  } finally {
    isCreatingReview.value = false
  }
}

const copyLink = async () => {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(reviewLink.value)
      ElMessage.success('链接已复制')
    } else {
      // Fallback for non-secure contexts or older browsers
      const textArea = document.createElement("textarea")
      textArea.value = reviewLink.value
      
      // Ensure textarea is not visible but part of the DOM
      textArea.style.position = "fixed"
      textArea.style.left = "-9999px"
      textArea.style.top = "0"
      
      document.body.appendChild(textArea)
      textArea.focus()
      textArea.select()
      
      const successful = document.execCommand('copy')
      document.body.removeChild(textArea)
      
      if (successful) {
        ElMessage.success('链接已复制')
      } else {
        throw new Error('Copy command failed')
      }
    }
  } catch (err) {
    console.error('Failed to copy text: ', err)
    ElMessage.error('复制失败，请手动复制')
  }
}

// -----------------------------------------------------------
// 核心逻辑函数定义 (提前定义以供 watch 使用)
// -----------------------------------------------------------

const selectNote = (note: any) => { currentNote.value = note }

// 加载任务数据
const loadByTaskId = async (tid: string) => {
  if (!tid) return
  try {
    const resp = await listFissionNotesByTask(tid)
    const items = (resp.data.items || []).map((i: any) => ({
      ...i,
      images: Array.isArray(i.images) ? i.images : []
    }))
    
    // 只有当这个请求对应的任务仍然是当前选中任务时，才更新 UI
    if (activeTaskId.value === tid) {
      fissionList.value = items
      // 更新状态中的 total
      if (taskStates[tid]) {
         taskStates[tid].total = Math.max(taskStates[tid].total, items.length)
      }
      
      if (!currentNote.value && fissionList.value.length > 0) {
        selectNote(fissionList.value[0])
      }
    }
  } catch (e) {
    console.error('加载任务数据失败', e)
  }
}

// 切换任务
const switchTask = async (task: TaskItem) => {
  if (activeTaskId.value === task.taskId) return
  activeTaskId.value = task.taskId
  currentNote.value = null
  selectedIds.value = []
  fissionList.value = [] // 先清空，避免显示上一个任务的数据
  await loadByTaskId(task.taskId)
}

// 移除任务
const removeTask = (task: TaskItem) => {
  // 关闭 SSE
  if (taskStates[task.taskId]?.eventSource) {
    taskStates[task.taskId].eventSource?.close()
  }
  delete taskStates[task.taskId]
  taskStore.removeTask(task.taskId)
}

// SSE 管理
const startTaskMonitor = (tid: string) => {
  if (taskStates[tid]?.eventSource) return
  
  // 初始化状态对象
  if (!taskStates[tid]) {
    taskStates[tid] = { status: 'PENDING', progress: 0, message: '连接中...', total: 0, current: 0 }
  }

  const es = openTaskStream(tid)
  taskStates[tid].eventSource = es
  
  es.onopen = () => { 
    if(taskStates[tid]) taskStates[tid].status = 'STARTED' 
  }
  
  es.onmessage = (e) => {
     try {
       const data = JSON.parse(e.data)
       if (data.status === 'CONNECTED') return
       
       if (!taskStates[tid]) return
       const state = taskStates[tid]
       
       state.status = data.state
       state.current = Number(data.current || 0)
       state.total = Number(data.total || 0)
       
       // 计算进度
       state.progress = typeof data.progress === 'number' 
         ? data.progress 
         : (state.total ? Math.round((state.current / state.total) * 100) : 0)
         
       // 消息
       if (data.state === 'FAILURE') state.message = '生成失败'
       else if (data.state === 'SUCCESS' || data.state === 'FINISHED' || state.progress >= 100) state.message = '已完成'
       else if (data.state === 'STARTED') state.message = '已开始'
       else state.message = `生成中 ${state.current}/${state.total}`
       
       // 实时更新中间列表 (仅当是当前查看的任务时)
       if (tid === activeTaskId.value && data.new_items && Array.isArray(data.new_items)) {
          data.new_items.forEach((item: any) => {
             // 避免重复
             if (!fissionList.value.find(existing => existing.id === item.id)) {
                if (typeof item.images === 'string') {
                   try { item.images = JSON.parse(item.images) } catch {}
                }
                if (!Array.isArray(item.images)) item.images = []
                fissionList.value.push(item)
             }
          })
          // 自动选中第一个
          if (!currentNote.value && fissionList.value.length > 0) {
             selectNote(fissionList.value[0])
          }
       }
       
       // 结束关闭
       if (['SUCCESS', 'FAILURE', 'FINISHED'].includes(data.state)) {
         es.close()
         state.eventSource = undefined
         if (data.state === 'SUCCESS' && tid === activeTaskId.value) {
            // 确保数据完整
            loadByTaskId(tid)
         }
       }
     } catch(e) {
       console.error(e)
     }
  }
  
  es.onerror = () => {
     if(taskStates[tid]) {
       taskStates[tid].message = '连接断开'
       if(taskStates[tid].eventSource) {
         taskStates[tid].eventSource?.close()
         taskStates[tid].eventSource = undefined
       }
     }
  }
}

// 监听任务列表，自动启动 SSE
watch(() => taskList.value, (tasks) => {
  tasks.forEach(t => {
    // 如果没有状态记录，初始化
    if (!taskStates[t.taskId]) {
      taskStates[t.taskId] = { status: 'PENDING', progress: 0, message: '等待中', total: 0, current: 0 }
    }
    // 如果任务看似未完成，启动 SSE
    // 这里简单判定：只要不在内存里有 SUCCESS/FAILURE 状态，就尝试连接
    // 优化：可以增加一个机制，如果后端返回已完成，则不再重试
    const s = taskStates[t.taskId].status
    if (s !== 'SUCCESS' && s !== 'FINISHED' && s !== 'FAILURE') {
      startTaskMonitor(t.taskId)
    }
  })
  
  // 默认选中第一个
  if (!activeTaskId.value && tasks.length > 0) {
    switchTask(tasks[0])
  } else if (activeTaskId.value && !tasks.find(t => t.taskId === activeTaskId.value)) {
    // 如果当前选中的任务被删除了
    if (tasks.length > 0) switchTask(tasks[0])
    else {
      activeTaskId.value = ''
      fissionList.value = []
      currentNote.value = null
    }
  }
}, { immediate: true, deep: true })


// -----------------------------------------------------------
// 其他业务逻辑
// -----------------------------------------------------------

const onImagesOrderUpdate = () => {
  if (!currentNote.value) return
  const id = currentNote.value.id
  const item = fissionList.value.find(i => i.id === id)
  if (item) item.images = [...(currentNote.value.images || [])]
}

const persistImages = async () => {
  if (!currentNote.value?.id) return
  try {
    await updateFissionNoteImages(currentNote.value.id, currentNote.value.images)
  } catch (e) { ElMessage.error('保存图片失败') }
}

const onDragChange = () => {
  onImagesOrderUpdate()
  persistImages()
}

const handleUploadChange = async (file: any) => {
  if (!currentNote.value?.id) return
  const files: File[] = file?.raw ? [file.raw] : []
  if (files.length === 0) return
  isImageUploading.value = true
  try {
    const resp = await uploadFissionNoteImages(currentNote.value.id, files)
    const added = (resp.data.added || [])
    currentNote.value.images = [...(currentNote.value.images || []), ...added]
    onImagesOrderUpdate()
    await persistImages()
    ElMessage.success('图片上传成功')
  } catch (e) {
    ElMessage.error('图片上传失败')
  } finally {
    isImageUploading.value = false
  }
}

const removeImage = async (idx: number) => {
  if (!currentNote.value) return
  const imgs = [...(currentNote.value.images || [])]
  imgs.splice(idx, 1)
  currentNote.value.images = imgs
  onImagesOrderUpdate()
  try {
    await persistImages()
    ElMessage.success('已删除')
  } catch (e) { ElMessage.error('删除失败') }
}

const handleUpload = async () => {
  if (!currentNote.value) {
    return
  }
  isUploading.value = true
  try {
    const res = await createPublishRecord({ 
      fission_id: currentNote.value.id,
      title: currentNote.value.title,
      content: currentNote.value.content,
      images: currentNote.value.images
    })
    if (res.data?.status === 'existed') {
      ElMessage.success('结果已保存')
    } else {
      ElMessage.success('已保存至发布记录')
    }
    // currentNote.value.status = 1
  } catch (e) { ElMessage.error('保存失败') } 
  finally { isUploading.value = false }
}

const handleBulkDownload = async () => {
  isZipDownloading.value = true
  try {
    const notes = selectedIds.value.length > 0 
      ? fissionList.value.filter(n => selectedIds.value.includes(n.id)) 
      : fissionList.value
    await downloadNotesZip(notes, `task_${activeTaskId.value}_notes.zip`)
    ElMessage.success('打包下载已开始')
  } catch (e) { ElMessage.error('打包下载失败') } 
  finally { isZipDownloading.value = false }
}

const toggleSelected = (item: any) => {
  const idx = selectedIds.value.indexOf(item.id)
  if (idx >= 0) selectedIds.value.splice(idx, 1)
  else selectedIds.value.push(item.id)
}

const toggleSelectAll = (val: boolean) => {
  selectedIds.value = val ? fissionList.value.map(i => i.id) : []
}

onBeforeUnmount(() => {
  // 关闭所有连接
  Object.values(taskStates).forEach(s => s.eventSource?.close())
})
</script>

<style scoped>
.list-enter-active,
.list-leave-active {
  transition: all 0.3s ease;
}
.list-enter-from,
.list-leave-to {
  opacity: 0;
  transform: translateY(20px);
}
.scrollbar-hide::-webkit-scrollbar {
    display: none;
}
.scrollbar-hide {
    -ms-overflow-style: none;
    scrollbar-width: none;
}
</style>
