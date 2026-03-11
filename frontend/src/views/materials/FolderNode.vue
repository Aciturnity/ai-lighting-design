<template>
  <div class="folder-node">
    <!-- 文件夹项 -->
    <div
      :class="[
        'folder-item flex items-center px-3 py-2 rounded-md cursor-pointer transition-colors mb-1',
        selectedFolderId === folder.id
          ? 'bg-blue-50 text-blue-600 border-l-2 border-blue-600'
          : 'hover:bg-gray-100 text-gray-700'
      ]"
      :style="{ paddingLeft: `${level * 20 + 12}px` }"
      @click="handleSelect"
      @dragover.prevent
      @drop="onDrop"
    >
      <!-- 展开/收起图标 -->
      <el-icon
        v-if="hasChildren"
        class="mr-1 text-xs transition-transform cursor-pointer"
        :class="{ 'rotate-90': isExpanded }"
        @click.stop="toggleExpand"
      >
        <ArrowRight />
      </el-icon>
      <div v-else class="w-4 mr-1"></div>

      <!-- 文件夹图标 -->
      <el-icon class="mr-2">
        <Folder v-if="!isExpanded" />
        <FolderOpened v-else />
      </el-icon>

      <!-- 文件夹名称 -->
      <el-tooltip :content="folder.name" placement="top">
        <span class="text-sm min-w-0 flex-1 truncate pr-2">{{ folder.name }}</span>
      </el-tooltip>

      <!-- 操作按钮 -->
      <div class="folder-actions opacity-0 hover:opacity-100 flex items-center space-x-1 flex-shrink-0">
        <el-button type="primary" size="small" text @click.stop="createChild" class="p-1">
          <el-icon class="text-xs"><Plus /></el-icon>
        </el-button>
        <el-dropdown @command="onMoreCommand">
          <span class="el-dropdown-link">
            <el-button size="small" text class="p-1">
              <el-icon class="text-sm"><MoreFilled /></el-icon>
            </el-button>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="edit">重命名</el-dropdown-item>
              
              <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <span class="p-1 cursor-grab" draggable="true" @dragstart="onDragStart">
          <el-icon class="text-xs"><Rank /></el-icon>
        </span>
      </div>

      <!-- 素材数量 -->
      <span class="ml-2 text-xs text-gray-500">
        {{ folder.material_count || 0 }}
      </span>
    </div>

    <!-- 子文件夹 -->
    <div v-if="hasChildren && isExpanded">
      <FolderNode
        v-for="child in folder.children"
        :key="child.id"
        :folder="child"
        :selected-folder-id="selectedFolderId"
        :level="level + 1"
        @select="$emit('select', $event)"
        @toggle-expand="$emit('toggleExpand', $event)"
        @create="$emit('create', $event)"
        @edit="$emit('edit', $event)"
        @delete="$emit('delete', $event)"
        @drag-start="$emit('drag-start', $event)"
        @drag-over="$emit('drag-over', $event)"
        @drop="$emit('drop', $event)"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { CategoryTreeNode, CategoryInfo } from '@/types/category'
import {
  Folder, FolderOpened, ArrowRight, Plus, Edit, Delete, MoreFilled, Rank
} from '@element-plus/icons-vue'

interface Props {
  folder: CategoryTreeNode
  selectedFolderId?: number | null
  level?: number
}

interface Emits {
  (e: 'select', folderId: number | null): void
  (e: 'toggleExpand', folderId: number): void
  (e: 'create', parentId: number): void
  (e: 'edit', folder: CategoryTreeNode): void
  (e: 'delete', folder: CategoryTreeNode): void
  (e: 'drag-start', folderId: number): void
  (e: 'drag-over', folderId: number): void
  (e: 'drop', payload: { sourceId: number; targetId: number }): void
}

const props = withDefaults(defineProps<Props>(), {
  selectedFolderId: null,
  level: 0
})

const emit = defineEmits<Emits>()

// 展开状态 - 使用计算属性确保响应外部状态变化
const isExpanded = computed(() => props.folder.isExpanded || false)

// 计算属性
const hasChildren = computed(() => {
  return props.folder.children && props.folder.children.length > 0
})

// 选择文件夹
const handleSelect = () => {
  emit('select', props.folder.id)
}

// 切换展开/收起
const toggleExpand = () => {
  emit('toggleExpand', props.folder.id)
}

// 创建子文件夹
const createChild = () => {
  emit('create', props.folder.id)
}

// 编辑文件夹
const editFolder = () => {
  emit('edit', props.folder)
}

// 删除文件夹
const deleteFolder = () => {
  emit('delete', props.folder)
}

const onDragStart = (e: DragEvent) => {
  if (!e.dataTransfer) return
  e.dataTransfer.setData('text/plain', String(props.folder.id))
}

const onDrop = (e: DragEvent) => {
  if (!e.dataTransfer) return
  const sourceId = Number(e.dataTransfer.getData('text/plain'))
  const targetId = props.folder.id
  if (sourceId && targetId) {
    emit('drop', { sourceId, targetId })
  }
}

const onMoreCommand = (cmd: string) => {
  if (cmd === 'edit') {
    editFolder()
  } else if (cmd === 'delete') {
    deleteFolder()
  }
}
</script>

<style scoped>
.folder-node {
  user-select: none;
}

.folder-item {
  position: relative;
  transition: all 0.2s ease;
}

.folder-item:hover .folder-actions {
  opacity: 1;
}

.folder-actions {
  transition: opacity 0.2s ease;
}

/* 选中状态边框效果 */
.folder-item.border-l-2 {
  border-left-width: 3px;
}

/* 输入框样式 */
.folder-item :deep(.el-input__wrapper) {
  padding: 2px 8px;
  box-shadow: none;
  border: 1px solid #d1d5db;
}
</style>
