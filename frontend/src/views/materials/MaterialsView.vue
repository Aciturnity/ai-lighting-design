<template>
  <div class="h-full flex">
    <!-- 左侧文件夹树 -->
    <div class="w-1/6 min-w-[200px] h-full flex flex-col">
      <FolderTree
        :total-materials="totalMaterials"
        @select="selectCategory"
      />
    </div>
    <el-image-viewer
      v-if="viewerVisible"
      :url-list="previewSrcList"
      :initial-index="viewerIndex"
      @close="viewerVisible = false"
    />
    <!-- 右侧内容区域 -->
    <div class="flex-1 flex flex-col">
      <!-- 工具栏 -->
      <div class="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-6">
        <div class="flex items-center space-x-3">
          <h2 class="text-xl font-semibold text-gray-800">素材库</h2>
          <div v-if="selectedCategory" class="text-sm text-gray-500">
            > {{ getCurrentFolderName }}
          </div>
        </div>

        <!-- 右侧操作按钮 -->
        <div class="flex items-center space-x-3">
          <!-- 搜索框 -->
          <el-input
            v-model="searchQuery"
            placeholder="搜索素材..."
            prefix-icon="Search"
            class="w-64"
            clearable
            @input="handleSearch"
          />

          <!-- AI裂变按钮 -->
          <el-button
            type="primary"
            size="large"
            :disabled="selectedMaterials.length === 0"
            @click="handleAIFracture"
            class="btn-hover"
          >
            <el-icon class="animate-pulse"><MagicStick /></el-icon>
            AI裂变
            <el-badge
              v-if="selectedMaterials.length > 0"
              :value="selectedMaterials.length"
              class="ml-2"
            />
          </el-button>
        </div>
      </div>

      <!-- 内容区域 -->
      <div
        class="flex-1 overflow-auto p-6"
        v-infinite-scroll="loadMore"
        :infinite-scroll-disabled="loading || !hasMore"
        :infinite-scroll-distance="100"
        :infinite-scroll-delay="200"
      >
      <!-- 非叶子节点提示信息 -->
      <div v-if="isNonLeafNode" class="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <div class="flex items-center">
          <el-icon class="text-blue-500 mr-2"><InfoFilled /></el-icon>
          <span class="text-sm text-blue-700">
            当前显示文件夹 "<strong>{{ getCurrentFolderName }}</strong>" 下所有子文件夹的素材
          </span>
        </div>
      </div>

      <!-- 上传区域 - 只有叶子节点才显示 -->
      <div v-if="isLeafNode" class="mb-6">
        <el-upload
          ref="uploadRef"
          :action="uploadUrl"
          :headers="uploadHeaders"
          :data="uploadDataCategoryID"
          :before-upload="beforeUpload"
          :on-success="handleUploadSuccess"
          :on-error="handleUploadError"
          :file-list="fileList"
          multiple
          drag
          :show-file-list="false"
          class="w-full"
        >
          <div class="upload-area">
            <el-icon class="upload-icon"><UploadFilled /></el-icon>
            <div class="upload-text">
              <p class="text-lg font-medium">将文件拖到此处，或<em>点击上传</em></p>
              <p class="text-sm text-gray-500 mt-2">
                支持 JPG、PNG、GIF、WebP 格式，单个文件不超过 20MB
              </p>
            </div>
          </div>
        </el-upload>
      </div>

      <!-- 素材网格 -->
      <div class="materials-grid grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-4">
        <!-- 素材卡片 -->
        <div
          v-for="material in materials"
          :key="material.id"
          :class="[
            'material-card aspect-square rounded-lg overflow-hidden bg-white shadow-md hover:shadow-xl transition-all duration-300 transform hover:scale-105 cursor-pointer relative group',
            selectedMaterials.includes(material.id) ? 'ring-2 ring-blue-600' : ''
          ]"
          @click="toggleMaterialSelection(material.id)"
        >
          <el-image
            :src="material.thumbnail_path || material.file_path"
            :preview-src-list="previewSrcList"
            :initial-index="materials.findIndex(m => m.id === material.id)"
            fit="cover"
            lazy
            class="w-full h-full object-cover"
            @click.stop
          />

          <!-- 选中状态 -->
          <div
            v-if="selectedMaterials.includes(material.id)"
            class="absolute top-2 right-2 w-6 h-6 bg-blue-600 rounded-full
                   flex items-center justify-center z-10"
          >
            <el-icon class="text-white text-sm"><Check /></el-icon>
          </div>

          <!-- 悬浮操作栏 -->
          <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-50
                        transition-all duration-200 flex items-center justify-center opacity-0
                        group-hover:opacity-100">
            <div class="flex space-x-2">
              <el-button
                size="small"
                type="primary"
                circle
                @click.stop="openViewer(material)"
              >
                <el-icon><View /></el-icon>
              </el-button>
              <el-button
                size="small"
                type="primary"
                circle
                @click.stop="downloadMaterial(material)"
              >
                <el-icon><Download /></el-icon>
              </el-button>
              <el-button
                size="small"
                type="success"
                circle
                @click.stop="selectForAI(material)"
              >
                <el-icon><MagicStick /></el-icon>
              </el-button>
              <el-button
                size="small"
                type="danger"
                circle
                @click.stop="deleteMaterial(material)"
              >
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 底部信息 -->
          <div class="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black to-transparent
                        p-2 text-white">
            <p class="text-xs truncate">{{ material.original_filename }}</p>
            <p class="text-xs opacity-75">{{ formatFileSize(material.file_size) }}</p>
          </div>
        </div>

        <!-- 加载更多 -->
        <div
          v-if="hasMore && !loading"
          @click="loadMore"
          class="aspect-square rounded-lg border-2 border-dashed border-gray-300
                 hover:border-blue-400 hover:bg-blue-50 flex flex-col items-center justify-center
                 cursor-pointer transition-all duration-200"
        >
          <el-icon class="text-3xl text-gray-400"><MoreFilled /></el-icon>
          <span class="text-sm text-gray-500 mt-2">加载更多</span>
        </div>
      </div>

      <!-- 加载状态 -->
      <div v-if="loading && materials.length === 0" class="flex justify-center items-center py-12">
        <el-icon class="loading-icon"><Loading /></el-icon>
        <span class="ml-2 text-gray-500">加载中...</span>
      </div>

      <!-- 空状态 -->
      <div v-if="!loading && materials.length === 0" class="text-center py-12">
        <el-icon class="text-6xl text-gray-300"><Picture /></el-icon>
        <p class="text-gray-500 mt-4">暂无素材</p>
        <p class="text-gray-400 text-sm mt-2">上传一些图片开始使用吧</p>
      </div>
    </div>

    
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { API_BASE_URL } from '@/config/env'
import { getMaterialByCategoryId, deleteMaterialByID} from '@/api/material'
import {
  UploadFilled, Search, Folder, Plus, Check, MagicStick,
  Delete, Loading, MoreFilled, Picture, InfoFilled, Download, View
} from '@element-plus/icons-vue'
import FolderTree from './FolderTree.vue'
import { useCategoryStore } from '@/stores/category'

const authStore = useAuthStore()
const categoryStore = useCategoryStore()

// 状态
const materials = ref<any[]>([])
const selectedMaterials = ref<number[]>([])
const searchQuery = ref('')
const loading = ref(false)
const hasMore = ref(true)
const page = ref<number>(1)
const pageSize = ref<number>(10)
const totalMaterials = ref<number>(0)
const loadSeq = ref(0)

// 使用computed从store获取当前选中的分类ID，确保状态一致性
const selectedCategory = computed(() => categoryStore.selectedCategoryId)

// 检测是否为叶子节点（没有子节点的文件夹）
const isLeafNode = computed(() => {
  // 如果没有选中分类（全部素材），视为叶子节点
  if (!selectedCategory.value) return false
  // 检查是否有子节点
  return !categoryStore.hasChildren(selectedCategory.value)
})

// 检测是否为非叶子节点（有子节点的文件夹）
const isNonLeafNode = computed(() => {
  return selectedCategory.value && categoryStore.hasChildren(selectedCategory.value)
})

// 上传相关
const uploadRef = ref()
const fileList = ref([])
const uploadUrl = computed(() => `${API_BASE_URL}/materials/upload`)
const uploadHeaders = computed(() => ({
  Authorization: `Bearer ${authStore.token}`
}))

const previewSrcList = computed(() => materials.value.map(m => m.file_path))
const viewerVisible = ref(false)
const viewerIndex = ref(0)

const uploadDataCategoryID = computed(() => ({
  category_id: selectedCategory.value
}))


// 选择分类
const selectCategory = (categoryId: number | null) => {
  // 使用store的方法设置选中分类，确保状态一致性
  categoryStore.setSelectedCategory(categoryId)
  page.value = 1
  materials.value = []
  loadMaterials()
}

// 搜索处理
const handleSearch = () => {
  page.value = 1
  materials.value = []
  loadMaterials()
}

const fetchMaterialsPage = (pageNum: number, sizeNum: number, recursive: boolean) => {
  return getMaterialByCategoryId(
    selectedCategory.value,
    { page: pageNum, size: sizeNum },
    recursive
  )
}

const appendUniqueById = (items: any[]) => {
  const existing = new Set(materials.value.map(m => m.id))
  const append = (items || []).filter(m => !existing.has(m.id))
  materials.value = [...materials.value, ...append]
}

const loadMaterials = async () => {
  if (loading.value) return
  loading.value = true
  const seq = ++loadSeq.value
  try {
    const recursive = !!isNonLeafNode.value
    const response = await fetchMaterialsPage(page.value, pageSize.value, recursive)
    if (seq !== loadSeq.value) return
    const data = response.data
    const items = data.items || []
    if (page.value === 1) {
      materials.value = items
    } else {
      appendUniqueById(items)
    }
    totalMaterials.value = data.total
    hasMore.value = data.page < data.pages
    updateTotalMaterials()
  } catch (error) {
    console.error('Load materials error:', error)
    ElMessage.error('加载素材失败')
  } finally {
    if (seq === loadSeq.value) {
      loading.value = false
    }
  }
}

// 更新总素材数量
const updateTotalMaterials = () => {
  if (selectedCategory.value === null) {
    // 全部素材：从分类数据中计算总数
    totalMaterials.value = categoryStore.categories.reduce((total, category) => {
      return total + (category.material_count || 0)
    }, 0)
  } else {
    // 特定文件夹：使用文件夹的素材数量
    const folder = categoryStore.getCategoryById(selectedCategory.value)
    totalMaterials.value = folder?.material_count || 0
  }
}

// 获取当前文件夹名称
const getCurrentFolderName = computed(() => {
  if (!selectedCategory.value) return ''
  const folder = categoryStore.getCategoryById(selectedCategory.value)
  return folder ? folder.name : ''
})

// 加载更多
const loadMore = () => {
  if (loading.value || !hasMore.value) return
  page.value++
  loadMaterials()
}

// 切换素材选择
const toggleMaterialSelection = (materialId: number) => {
  const index = selectedMaterials.value.indexOf(materialId)
  if (index > -1) {
    selectedMaterials.value.splice(index, 1)
  } else {
    selectedMaterials.value.push(materialId)
  }
}

// 上传前验证
const beforeUpload = (file: File) => {
  const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  const maxSize = 10 * 1024 * 1024 // 10MB

  if (!allowedTypes.includes(file.type)) {
    ElMessage.error('不支持的文件类型，请上传 JPG、PNG、GIF、WebP 格式的图片')
    return false
  }

  if (file.size > maxSize) {
    ElMessage.error('文件大小不能超过 10MB')
    return false
  }

  return true
}

// 上传成功
const handleUploadSuccess = (response: any, file: any) => {
  ElMessage.success('上传成功')
  page.value = 1
  materials.value = []
  loadMaterials()
}

// 上传失败
const handleUploadError = (error: any) => {
  console.error('Upload error:', error)
  ElMessage.error('上传失败')
}

// 使用 el-image 内置图片查看器进行预览
const openViewer = (material: any) => {
  const idx = materials.value.findIndex(m => m.id === material.id)
  viewerIndex.value = idx > -1 ? idx : 0
  viewerVisible.value = true
}

// 选择用于AI裂变
const selectForAI = (material: any) => {
  if (!selectedMaterials.value.includes(material.id)) {
    selectedMaterials.value.push(material.id)
  }
  ElMessage.success(`已选择 ${material.original_filename} 用于AI裂变`)
}

// 删除素材
const deleteMaterial = async (material: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除 ${material.original_filename} 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    // 调用删除API
    await deleteMaterialByID(material.id)
    ElMessage.success('删除成功')

    // 从列表中移除
    const index = materials.value.findIndex(m => m.id === material.id)
    if (index > -1) {
      materials.value.splice(index, 1)
    }

    // 从选中列表中移除
    const selectedIndex = selectedMaterials.value.indexOf(material.id)
    if (selectedIndex > -1) {
      selectedMaterials.value.splice(selectedIndex, 1)
    }
  } catch(error: any) {
    // 用户点击取消按钮，不显示错误消息
    if (error === 'cancel' || error === 'close') {
      return
    }
    
    // 真正的错误（API调用失败等）
    ElMessage.error('删除失败：' + (error.message || '未知错误'))
    console.error('删除材料失败:', error)
  }
}

// AI裂变处理
const handleAIFracture = () => {
  ElMessage.info(`已选择 ${selectedMaterials.value.length} 个素材进行AI裂变`)
  // TODO: 跳转到AI裂变页面或打开对话框
}



// 格式化文件大小
const formatFileSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const getFileNameFromUrl = (url: string) => {
  try {
    const u = new URL(url)
    const pathname = u.pathname
    const last = pathname.split('/').filter(Boolean).pop() || 'download'
    return decodeURIComponent(last)
  } catch {
    const parts = url.split('?')[0].split('/')
    return decodeURIComponent(parts.pop() || 'download')
  }
}

const extractNameFromContentDisposition = (header: string | null) => {
  if (!header) return null
  const m = header.match(/filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i)
  const encoded = m?.[1]
  const plain = m?.[2]
  if (encoded) return decodeURIComponent(encoded)
  if (plain) return plain
  return null
}

const downloadMaterial = async (material: any) => {
  if (!material) return
  const url = material.file_path
  const needsAuth = typeof url === 'string' && url.startsWith(API_BASE_URL)
  try {
    const res = await fetch(url, {
      mode: 'cors',
      headers: needsAuth ? { Authorization: `Bearer ${authStore.token}` } : {}
    })
    if (!res.ok) throw new Error('network')
    const cd = extractNameFromContentDisposition(res.headers.get('Content-Disposition'))
    const name = cd || material.original_filename || getFileNameFromUrl(url)
    const blob = await res.blob()
    const blobUrl = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = blobUrl
    a.download = name
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(blobUrl)
    ElMessage.success('下载开始')
  } catch (e) {
    try {
      const a = document.createElement('a')
      a.href = url
      a.download = material.original_filename || getFileNameFromUrl(url)
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      ElMessage.success('下载开始')
    } catch {
      ElMessage.error('下载失败')
    }
  }
}

// 页面初始化
onMounted(() => {
  // 初始化总素材数量
  updateTotalMaterials()
  loadMaterials()
})
</script>

<style scoped>
.upload-area {
  @apply flex flex-col items-center justify-center p-8;
}

.upload-icon {
  @apply text-6xl text-blue-500 mb-4;
}

.material-card {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.loading-icon {
  @apply animate-spin text-2xl text-blue-500;
}

/* 滚动条样式 */
.materials-grid {
  scrollbar-width: thin;
  scrollbar-color: #cbd5e1 #f1f5f9;
}

.materials-grid::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.materials-grid::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

.materials-grid::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

.materials-grid::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}
</style>