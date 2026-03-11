<template>
  <div class="folder-tree h-full bg-white border-r border-gray-200">
    <!-- 头部 -->
    <div class="p-4 border-b border-gray-200">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-semibold text-gray-700">文件夹</h3>
        <div class="flex items-center space-x-1">
          <el-button
            type="primary"
            size="small"
            text
            @click="expandAll"
            class="p-1"
            title="展开全部"
          >
            <el-icon><Expand /></el-icon>
          </el-button>
          <el-button
            type="primary"
            size="small"
            text
            @click="collapseAll"
            class="p-1"
            title="收起全部"
          >
            <el-icon><Fold /></el-icon>
          </el-button>
          <el-button
            type="primary"
            size="small"
            text
            @click="createRootFolder"
            class="p-1"
            title="新建文件夹"
          >
            <el-icon><Plus /></el-icon>
          </el-button>
        </div>
      </div>
    </div>

    <!-- 文件夹树 -->
    <div class="p-2 overflow-auto">
      <!-- 加载状态 -->
      <div v-if="categoryStore.loading && categoryStore.categories.length === 0"
           class="flex justify-center items-center py-8">
        <el-icon class="animate-spin text-blue-500 mr-2"><Loading /></el-icon>
        <span class="text-sm text-gray-500">加载中...</span>
      </div>

      <!-- 全部素材 -->
      <div
        :class="[
          'folder-item flex items-center px-3 py-2 rounded-md cursor-pointer transition-colors mb-1',
          categoryStore.selectedCategoryId === null
            ? 'bg-blue-50 text-blue-600 border-l-2 border-blue-600'
            : 'hover:bg-gray-100 text-gray-700'
        ]"
        @click="selectFolder(null)"
      >
        <el-icon class="mr-2"><FolderOpened /></el-icon>
        <span class="text-sm">全部素材</span>
        <span class="ml-auto text-xs text-gray-500">{{ getTotalMaterialsCount }}</span>
      </div>

      <!-- 文件夹树结构 -->
      <div v-for="folder in categoryStore.categoryTree" :key="folder.id">
        <FolderNode
          :folder="folder"
          :selected-folder-id="categoryStore.selectedCategoryId"
          :level="0"
          @select="selectFolder"
          @toggle-expand="toggleExpand"
          @create="createChildFolder"
          @edit="editFolder"
          @delete="deleteFolder"
          @drag-start="onDragStart"
          @drag-over="onDragOver"
          @drop="onDrop"
        />
      </div>

      <!-- 空状态 -->
      <div v-if="!categoryStore.loading && categoryStore.categoryTree.length === 0"
           class="text-center py-8">
        <el-icon class="text-4xl text-gray-300 mb-2"><Folder /></el-icon>
        <p class="text-sm text-gray-500">暂无文件夹</p>
        <el-button
          type="primary"
          size="small"
          text
          @click="createRootFolder"
          class="mt-2"
        >
          <el-icon class="mr-1"><Plus /></el-icon>
          创建第一个文件夹
        </el-button>
      </div>
    </div>

    <!-- 文件夹对话框 -->
    <FolderDialog
      v-model="dialogVisible"
      :dialog-data="dialogData"
      @success="handleDialogSuccess"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, FolderOpened, Expand, Fold, Loading, Folder
} from '@element-plus/icons-vue'
import { useCategoryStore } from '@/stores/category'
import { validateCategoryMove } from '@/services/category'
import FolderNode from './FolderNode.vue'
import FolderDialog from './components/FolderDialog.vue'
import type { CategoryDialogData, CategoryInfo } from '@/types/category'

interface Props {
  totalMaterials?: number
}

interface Emits {
  (e: 'select', folderId: number | null): void
}

const props = withDefaults(defineProps<Props>(), {
  totalMaterials: 0
})

const emit = defineEmits<Emits>()

const categoryStore = useCategoryStore()

// 对话框相关
const dialogVisible = ref(false)
const dialogData = ref<CategoryDialogData>({
  visible: false,
  mode: 'create'
})

// 计算总素材数量
const getTotalMaterialsCount = computed(() => {
  // 优先使用从父组件传递的真实总数
  if (props.totalMaterials && props.totalMaterials > 0) {
    return props.totalMaterials
  }

  // 如果没有传递总数，则从分类数据中计算
  return categoryStore.categories.reduce((total, category) => {
    return total + (category.material_count || 0)
  }, 0)
})

// 选择文件夹
const selectFolder = (folderId: number | null) => {
  categoryStore.setSelectedCategory(folderId)
  emit('select', folderId)
}

// 展开/收起文件夹
const toggleExpand = (folderId: number) => {
  categoryStore.toggleCategoryExpanded(folderId)
}

// 展开所有文件夹
const expandAll = () => {
  categoryStore.expandAllCategories()
}

// 收起所有文件夹
const collapseAll = () => {
  categoryStore.collapseAllCategories()
}

// 创建根文件夹
const createRootFolder = () => {
  dialogData.value = {
    visible: true,
    mode: 'create',
    parentId: null
  }
  dialogVisible.value = true
}

// 创建子文件夹
const createChildFolder = (parentId: number) => {

  console.log('parentId', parentId)

  dialogData.value = {
    visible: true,
    mode: 'create',
    parentId
  }
  dialogVisible.value = true
}

// 编辑文件夹
const editFolder = (category: CategoryInfo) => {
  dialogData.value = {
    visible: true,
    mode: 'edit',
    category
  }
  dialogVisible.value = true
}


const onDragStart = (_id: number) => {}

const onDragOver = (_id: number) => {}

const onDrop = async (payload: { sourceId: number; targetId: number }) => {
  const { sourceId, targetId } = payload
  if (!sourceId || sourceId === targetId) {
    return
  }
  const validation = validateCategoryMove(categoryStore.categories, sourceId, targetId)
  if (!validation.valid) {
    ElMessage.error(validation.message || '非法移动')
    return
  }
  try {
    await categoryStore.updateCategory(sourceId, { parent_id: targetId })
    await categoryStore.loadCategories()
  } catch (error: any) {
    ElMessage.error(error.message || '移动失败')
  }
}

// 删除文件夹
const deleteFolder = async (category: CategoryInfo) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除文件夹"${category.name}"吗？${categoryStore.hasChildren(category.id) ? '\n注意：这将同时删除所有子文件夹和其中的素材。' : ''}`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: true
      }
    )

    await categoryStore.deleteCategory(category.id)
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 对话框操作成功处理
const handleDialogSuccess = async () => {
  // 重新加载数据
  try {
    await categoryStore.loadCategories()
  } catch (error) {
    console.error('重新加载数据失败:', error)
  }
}

// 初始化加载数据
onMounted(async () => {
  try {
    await categoryStore.loadCategories()
  } catch (error) {
    console.error('加载分类失败:', error)
  }
})
</script>

<style scoped>
.folder-tree {
  min-width: 200px;
}

.folder-item {
  font-size: 14px;
}

/* 滚动条样式 */
.folder-tree .overflow-auto {
  scrollbar-width: thin;
  scrollbar-color: #cbd5e1 #f8fafc;
}

.folder-tree .overflow-auto::-webkit-scrollbar {
  width: 4px;
}

.folder-tree .overflow-auto::-webkit-scrollbar-track {
  background: #f8fafc;
}

.folder-tree .overflow-auto::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 2px;
}

.folder-tree .overflow-auto::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}
</style>
