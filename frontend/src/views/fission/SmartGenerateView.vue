<template>
  <div class="p-4 h-[calc(100vh-80px)]">
    <div class="flex h-full gap-4">
      
      <!-- 左侧：笔记选择区 (20%) -->
      <div class="w-1/5 flex flex-col bg-base-100 rounded-lg shadow-sm border border-gray-200 overflow-hidden">
        <div class="p-3 border-b bg-gray-50 flex justify-between items-center">
          <h2 class="font-semibold text-gray-700">选择笔记</h2>
          <span class="text-xs text-gray-500">已处理</span>
        </div>
        <div class="flex-1 overflow-y-auto p-2 space-y-2">
          <div 
            v-for="note in noteList" 
            :key="note.note_id"
            class="p-3 rounded-lg cursor-pointer transition-all duration-200 border hover:shadow-md"
            :class="activeNoteId === note.note_id ? 'bg-blue-50 border-blue-200 ring-1 ring-blue-200' : 'bg-white border-gray-100 hover:border-blue-100'"
            @click="selectNote(note)"
          >
            <div class="flex gap-3">
              <div class="w-12 h-12 flex-shrink-0 rounded overflow-hidden bg-gray-100">
                <img :src="note.cover" class="w-full h-full object-cover" />
              </div>
              <div class="flex-1 min-w-0">
                <div class="text-sm font-medium text-gray-800 truncate mb-1">{{ note.title || '无标题' }}</div>
                <div class="flex items-center gap-2">
                  <span class="text-xs text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded">ID: {{ note.note_id.slice(0,8) }}...</span>
                  <span class="text-xs text-gray-400">{{ note.originals.length }}组素材</span>
                </div>
              </div>
            </div>
          </div>
          
          <div v-if="noteList.length === 0" class="text-center py-10 text-gray-400 text-sm">
            暂无已加工素材
          </div>
        </div>
      </div>

      <!-- 中间：矩阵组装区 (50%) -->
      <div class="w-1/2 flex flex-col bg-base-100 rounded-lg shadow-sm border border-gray-200 overflow-hidden">
        <div class="p-3 border-b bg-gray-50 flex justify-between items-center">
          <h2 class="font-semibold text-gray-700">矩阵组装工作台</h2>
          <div class="text-xs text-gray-500 flex items-center gap-2">
            <el-tag size="small" type="info">可拖拽调整顺序</el-tag>
            <span v-if="activeNote" class="text-blue-600 font-medium">
              预计组合: {{ totalCombinations }} 种
            </span>
          </div>
        </div>
        
        <div class="flex-1 overflow-y-auto p-4 bg-gray-50/50 relative">
          <div v-if="activeNote" class="space-y-6">
             <!-- 原笔记信息展示 -->
            <div class="bg-white p-4 rounded-lg border border-blue-100 shadow-sm mb-4">
              <div class="flex gap-4">
                 <div class="w-20 h-20 flex-shrink-0 rounded bg-gray-100 overflow-hidden">
                   <el-image 
                    :src="activeNote.cover" 
                    fit="cover"
                    :hide-on-click-modal="true"
                    class="w-full h-full"
                    :preview-src-list="[activeNote.cover || '']"
                    :preview-teleported="true"
                   />
                 </div>
                 <div class="flex-1 min-w-0">
                   <h3 class="font-bold text-gray-800 text-lg mb-2 truncate">{{ activeNote.title }}</h3>
                   
                   <el-popover
                     placement="bottom-start"
                     :width="400"
                     trigger="hover"
                     :content="activeNote.content"
                   >
                     <template #reference>
                       <p class="text-sm text-gray-600 line-clamp-2 bg-gray-50 p-2 rounded cursor-help hover:bg-gray-100 transition-colors">
                         {{ activeNote.content }}
                       </p>
                     </template>
                     <div class="text-sm text-gray-700 whitespace-pre-wrap max-h-[300px] overflow-y-auto">
                       {{ activeNote.content }}
                     </div>
                   </el-popover>
                 </div>
              </div>
            </div>

            <!-- 矩阵拖拽区域 -->
            <draggable 
              v-model="matrixRows" 
              item-key="id"
              handle=".drag-handle"
              ghost-class="ghost-row"
              class="space-y-4"
            >
              <template #item="{ element: row, index }">
                <div class="bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden group">
                  <!-- 行头：原图 -->
                  <div class="flex items-stretch min-h-[100px]">
                    <div class="w-28 bg-gray-50 border-r border-gray-100 p-3 flex flex-col items-center justify-center relative flex-shrink-0">
                      <div class="absolute left-1 top-1/2 -translate-y-1/2 cursor-move drag-handle opacity-0 group-hover:opacity-100 transition-opacity p-1 text-gray-400 hover:text-blue-500">
                         <el-icon :size="16"><Grid /></el-icon>
                      </div>
                      <el-image 
                        :src="row.url" 
                        fit="cover" 
                        :hide-on-click-modal="true"
                        class="w-20 h-20 rounded border border-gray-200"
                        :preview-src-list="[row.url]"
                        :preview-teleported="true"
                      />
                      <span class="text-xs text-gray-500 mt-2 font-mono">组 {{ index + 1 }}</span>
                    </div>
                    
                    <!-- 行内容：仿图列表 -->
                    <div class="flex-1 p-3 overflow-x-auto flex items-center gap-3">
                      <div 
                        v-for="img in row.imitations" 
                        :key="img.id"
                        class="relative w-20 h-20 flex-shrink-0 cursor-pointer group/img"
                        @click="toggleSelection(row.id, img.id)"
                      >
                        <el-image 
                          :src="img.url" 
                          fit="cover" 
                          class="w-full h-full rounded transition-all duration-200"
                          :class="isSelected(row.id, img.id) ? 'ring-2 ring-blue-500 ring-offset-1' : 'opacity-60 grayscale'"
                        />
                        <div class="absolute top-1 right-1" v-if="isSelected(row.id, img.id)">
                           <el-icon class="bg-blue-500 text-white rounded-full p-0.5 text-xs"><Select /></el-icon>
                        </div>
                      </div>
                      
                      <div v-if="row.imitations.length === 0" class="text-sm text-gray-400 italic px-4">
                        暂无仿图数据
                      </div>
                    </div>
                  </div>
                </div>
              </template>
            </draggable>

          </div>
          
          <div v-else class="h-full flex flex-col items-center justify-center text-gray-400">
            <el-icon :size="48" class="mb-2 opacity-20"><Collection /></el-icon>
            <p>请从左侧选择一个笔记开始配置</p>
          </div>
        </div>
      </div>

      <!-- 右侧：AI控制台 (30%) -->
      <div class="w-[30%] flex flex-col bg-base-100 rounded-lg shadow-sm border border-gray-200">
        <div class="p-3 border-b bg-gray-50">
          <h2 class="font-semibold text-gray-700">AI 生成控制台</h2>
        </div>
        
        <div class="flex-1 overflow-y-auto p-5 space-y-6">
          
          <!-- 核心词 -->
          <div>
            <label class="label font-medium text-gray-700">
              <span class="label-text flex items-center gap-1">
                核心关键词
                <el-tooltip content="将会被嵌入到标题和正文中" placement="top">
                  <el-icon class="text-gray-400"><InfoFilled /></el-icon>
                </el-tooltip>
              </span>
            </label>
            <el-input
              v-model="config.keywords"
              type="textarea"
              :rows="3"
              placeholder="例如：显瘦、高腰、法式复古"
              class="w-full"
            />
          </div>

          <!-- 违禁词 -->
          <div>
            <label class="label font-medium text-gray-700">
              <span class="label-text">规避敏感词</span>
            </label>
            <el-input
              v-model="config.negativeWords"
              placeholder="例如：最好、第一、绝对"
              clearable
            />
          </div>

          <el-divider border-style="dashed" />

          <!-- 组合策略 -->
          <div>
            <div class="flex justify-between items-center mb-2">
              <span class="font-medium text-gray-700">预计生成数量</span>
              <span class="text-sm text-blue-600 font-mono">{{ totalCombinations }} 篇</span>
            </div>
            <el-slider 
              v-model="config.limit" 
              :min="1" 
              :max="Math.max(1, totalCombinations)" 
              :disabled="true"
              show-input
              size="small"
            />
            <p class="text-xs text-gray-500 mt-1">系统将基于最小仿图组数量生成 {{ totalCombinations }} 篇笔记 (每组图片唯一使用)</p>
          </div>

          <!-- 风格模版 -->
          <!-- <div>
            <label class="label font-medium text-gray-700">文案风格</label>
            <el-radio-group v-model="config.style" size="default" class="w-full grid grid-cols-3 gap-2">
              <el-radio-button label="种草风" value="种草风" />
              <el-radio-button label="干货风" value="干货风" />
              <el-radio-button label="测评风" value="测评风" />
            </el-radio-group>
          </div> -->

        </div>

        <!-- 底部操作栏 -->
        <div class="p-4 border-t bg-gray-50">
          <el-button 
            type="primary" 
            size="large" 
            class="w-full btn btn-primary shadow-lg shadow-blue-200" 
            :loading="isGenerating"
            :disabled="!activeNote || totalCombinations === 0"
            @click="handleGenerate"
          >
            <div class="flex items-center gap-2 text-lg">
              <el-icon><MagicStick /></el-icon>
              <span>立即生成</span>
            </div>
          </el-button>
        </div>
      </div>

    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import draggable from 'vuedraggable'
import { 
  Grid, 
  Select, 
  Collection, 
  InfoFilled, 
  MagicStick 
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { listNoteMatrix, createGenerateTask, type NoteMatrixItem, type OriginalItem } from '@/api/generate'
import { getTaskStatus } from '@/api/tasks'
import { useTaskStore } from '@/stores/task'

// 类型定义
interface MatrixRow extends OriginalItem {
  selectedImitations: Set<number> // 选中的仿图ID集合
}

// 状态
const noteList = ref<NoteMatrixItem[]>([])
const activeNoteId = ref<string | null>(null)
const activeNote = ref<NoteMatrixItem | null>(null)
const matrixRows = ref<MatrixRow[]>([]) // 用于拖拽的行数据
const isGenerating = ref(false)

const router = useRouter()
const ensureNoRunningTask = async (): Promise<boolean> => {
  const taskStore = useTaskStore()
  const existing = taskStore.taskId
  if (!existing) return true
  try {
    const { data } = await getTaskStatus(existing)
    const done = data?.status === 'SUCCESS' || data?.status === 'FAILURE'
    const stalePending = data?.status === 'PENDING' && (data?.current === 0 && data?.total === 0)
    if (!done && !stalePending) {
      ElMessage.warning('有生成任务正在进行，请在审核上传页查看进度')
      return false
    }
    taskStore.clearTaskId()
    return true
  } catch {
    // 查询失败时允许继续
    return true
  }
}

const config = ref({
  keywords: '',
  negativeWords: '',
  limit: 5,
  style: '种草风'
})

// 计算属性
const totalCombinations = computed(() => {
  if (matrixRows.value.length === 0) return 0
  // 计算每一行选中的数量
  const counts = matrixRows.value.map(row => row.selectedImitations.size)
  // 如果某一行没有选中任何图片，则组合数为0（假设每行都必须有一张图）
  if (counts.some(c => c === 0)) return 0
  // 最小数量 (决定生成篇数)
  return Math.min(...counts)
})

// 初始化
onMounted(async () => {
  await loadNotes()
})
const loadNotes = async () => {
  try {
    const { data } = await listNoteMatrix()
    noteList.value = data.items || []
    if (noteList.value.length > 0) {
      selectNote(noteList.value[0])
    }
  } catch (e) {
    ElMessage.error('加载笔记列表失败')
  }
}

const selectNote = (note: NoteMatrixItem) => {
  activeNoteId.value = note.note_id
  activeNote.value = note
  // 初始化矩阵行数据，默认选中所有仿图
  matrixRows.value = note.originals.map(o => ({
    ...o,
    selectedImitations: new Set(o.imitations.map(i => i.id))
  }))
  
  // 提取原笔记的正文或标题作为关键词参考
  // 这里简单做个清空，实际可以智能填充
  config.value.keywords = '' 
}

const toggleSelection = (rowId: number, imgId: number) => {
  const row = matrixRows.value.find(r => r.id === rowId)
  if (!row) return
  
  if (row.selectedImitations.has(imgId)) {
    // 如果是最后一张，阻止取消选择（保证每行至少有一张）
    if (row.selectedImitations.size <= 1) {
      ElMessage.warning('每一行至少保留一张图片')
      return
    }
    row.selectedImitations.delete(imgId)
  } else {
    row.selectedImitations.add(imgId)
  }
}

const isSelected = (rowId: number, imgId: number) => {
  const row = matrixRows.value.find(r => r.id === rowId)
  return row?.selectedImitations.has(imgId) || false
}

const handleGenerate = async () => {
  if (!activeNote.value) return
  
  isGenerating.value = true
  try {
    // 构造提交给后端的数据结构
    const payload = {
      source_note_id: activeNote.value.note_id,
      source_title: activeNote.value.title || '',
      source_content: activeNote.value.content || '',
      config: { ...config.value },
      // 关键：按当前拖拽后的顺序提交
      matrix: matrixRows.value.map(row => ({
        original_id: row.id,
        selected_imitations: Array.from(row.selectedImitations)
      }))
    }
    
    console.log('提交生成任务:', payload)
    // 调用后端生成接口
    const { data } = await createGenerateTask(payload)
    const taskStore = useTaskStore()
    
    // 支持多任务：添加到任务列表
    taskStore.addTask({
      taskId: data.task_id,
      sourceNoteId: activeNote.value.note_id,
      sourceNoteTitle: activeNote.value.title || '',
      sourceNoteCover: activeNote.value.cover || '',
      createdAt: Date.now(),
      status: 'PENDING'
    })

    // 跳转到审核上传页并携带源笔记参数
    router.push({
      path: '/fission/audit'
    })
    ElMessage.success(`任务已提交，ID: ${data.task_id}`)
  } catch (e) {
    console.log(e)
    ElMessage.error('生成失败')
  } finally {
    isGenerating.value = false
  }
}
// 监听总数变化，自动调整limit
watch(totalCombinations, (val) => {
  config.value.limit = val
}, { immediate: true })

</script>

<style scoped>
.ghost-row {
  opacity: 0.5;
  background: #f0f9ff;
  border: 2px dashed #3b82f6;
}
 </style>
