<template>
  <el-dialog
    v-model="dialogVisible"
    :title="dialogTitle"
    width="500px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="formData"
      :rules="formRules"
      label-width="80px"
      @submit.prevent="handleSubmit"
    >
      <el-form-item label="文件夹名称" prop="name">
        <el-input
          v-model="formData.name"
          placeholder="请输入文件夹名称"
          maxlength="100"
          show-word-limit
          clearable
        />
      </el-form-item>

      <el-form-item label="父文件夹" prop="parent_id" v-if="showParentSelect">
        <el-cascader
          v-model="selectedParentPath"
          :options="parentOptions"
          :props="cascaderProps"
          placeholder="选择父文件夹（留空为根文件夹）"
          clearable
          filterable
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="描述" prop="description">
        <el-input
          v-model="formData.description"
          type="textarea"
          :rows="3"
          placeholder="请输入描述（可选）"
          maxlength="500"
          show-word-limit
        />
      </el-form-item>

      <el-form-item label="排序" prop="sort_order">
        <el-input-number
          v-model="formData.sort_order"
          :min="0"
          :max="9999"
          placeholder="排序值"
          style="width: 100%"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          type="primary"
          :loading="loading"
          @click="handleSubmit"
        >
          {{ confirmButtonText }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, nextTick } from 'vue'
import { ElMessage, ElForm } from 'element-plus'
import type { FormItemRule } from 'element-plus'
import { useCategoryStore } from '@/stores/category'
import type { CategoryDialogData, CategoryCreate, CategoryUpdate } from '@/types/category'

interface Props {
  modelValue: boolean
  dialogData: CategoryDialogData
}

interface Emits {
  (e: 'update:modelValue', value: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

const categoryStore = useCategoryStore()

// 表单引用
const formRef = ref<InstanceType<typeof ElForm>>()

// 加载状态
const loading = ref(false)

// 对话框可见性
const dialogVisible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

// 对话框标题
const dialogTitle = computed(() => {
  const titles = {
    create: '新建文件夹',
    edit: '编辑文件夹',
    delete: '删除文件夹',
    move: '移动文件夹'
  }
  return titles[props.dialogData.mode] || '文件夹操作'
})

// 确认按钮文字
const confirmButtonText = computed(() => {
  const texts = {
    create: '创建',
    edit: '保存',
    delete: '删除',
    move: '移动'
  }
  return texts[props.dialogData.mode] || '确定'
})

// 表单数据
const formData = reactive<Partial<CategoryCreate & CategoryUpdate>>({
  name: '',
  parent_id: null,
  description: '',
  sort_order: 0
})

// 选择的父分类路径
const selectedParentPath = ref<number[]>([])

// 是否显示父分类选择
const showParentSelect = computed(() => {
  return props.dialogData.mode === 'move'
})

// 表单验证规则
const formRules: Record<string, FormItemRule[]> = {
  name: [
    { required: true, message: '请输入文件夹名称', trigger: 'blur' },
    { min: 1, max: 100, message: '名称长度在 1 到 100 个字符', trigger: 'blur' }
  ],
  sort_order: [
    { type: 'number', min: 0, max: 9999, message: '排序值范围 0-9999', trigger: 'blur' }
  ]
}

// 级联选择器配置
const cascaderProps = {
  value: 'id',
  label: 'name',
  children: 'children',
  checkStrictly: true,
  emitPath: false
}

// 父分类选项（构建树形结构）
const parentOptions = computed(() => {
  // 过滤掉当前编辑的分类及其子分类，避免循环引用
  const filterOptions = (categories: any[], excludeId?: number): any[] => {
    return categories
      .filter(category => {
        if (excludeId) {
          // 排除当前编辑的分类
          if (category.id === excludeId) return false
          // 排除当前分类的子分类
          const isDescendant = (parentId: number, childId: number): boolean => {
            const parent = categoryStore.getCategoryById(parentId)
            if (!parent) return false
            if (parent.id === childId) return true
            return parent.parent_id ? isDescendant(parent.parent_id, childId) : false
          }
          return !isDescendant(category.id, excludeId)
        }
        return true
      })
      .map(category => ({
        ...category,
        children: category.children ? filterOptions(category.children, excludeId) : []
      }))
  }

  return filterOptions(categoryStore.categoryTree, props.dialogData.category?.id)
})

// 监听对话框数据变化，初始化表单
watch(() => props.dialogData, (newData) => {
  if (newData.visible) {
    resetForm()

    if (newData.mode === 'edit' && newData.category) {
      // 编辑模式：填充现有数据
      Object.assign(formData, {
        name: newData.category.name,
        parent_id: newData.category.parent_id,
        description: newData.category.description || '',
        sort_order: newData.category.sort_order
      })
      selectedParentPath.value = newData.category.parent_id ? [newData.category.parent_id] : []
    } else if (newData.mode === 'create') {
      // 创建模式：设置默认父分类
      if (newData.parentId !== null && newData.parentId !== undefined) {
        formData.parent_id = newData.parentId
        selectedParentPath.value = []
      }
    } else if (newData.mode === 'move' && newData.category) {
      // 移动模式：只设置父分类
      formData.parent_id = newData.category.parent_id
      selectedParentPath.value = newData.category.parent_id ? [newData.category.parent_id] : []
    }
  }
}, { immediate: true, deep: true })

// 监听父分类选择变化
watch(selectedParentPath, (newPath) => {
  if (props.dialogData.mode === 'move') {
    formData.parent_id = newPath.length > 0 ? newPath[0] : null
  }
})

// 重置表单
const resetForm = () => {
  Object.assign(formData, {
    name: '',
    parent_id: null,
    description: '',
    sort_order: 0
  })
  selectedParentPath.value = []
  loading.value = false
}

// 关闭对话框
const handleClose = () => {
  dialogVisible.value = false
  resetForm()
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    loading.value = true

    const { mode, category } = props.dialogData

    if (mode === 'create') {
      // 创建分类
      await categoryStore.createCategory(formData as CategoryCreate, formData.parent_id)
    } else if (mode === 'edit' && category) {
      // 更新分类
      await categoryStore.updateCategory(category.id, formData as CategoryUpdate)
    } else if (mode === 'move' && category) {
      // 移动分类
      await categoryStore.updateCategory(category.id, {
        parent_id: formData.parent_id
      })
    }

    emit('success')
    handleClose()
  } catch (error: any) {
    console.error('操作失败:', error)
    ElMessage.error(error.message || '操作失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.dialog-footer {
  text-align: right;
}

:deep(.el-cascader) {
  width: 100%;
}

:deep(.el-form-item__label) {
  font-weight: 500;
}

:deep(.el-input-number) {
  width: 100%;
}

:deep(.el-input-number .el-input__inner) {
  text-align: left;
}
</style>
