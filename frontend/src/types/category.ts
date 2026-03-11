/**
 * 分类相关类型定义
 */

// 分类基础信息
export interface CategoryBase {
  name: string
  parent_id?: number | null
  description?: string | null
  sort_order?: number
}

// 创建分类请求
export interface CategoryCreate extends CategoryBase {}

// 更新分类请求
export interface CategoryUpdate extends Partial<CategoryBase> {}

// 分类响应信息
export interface CategoryInfo {
  id: number
  user_id: number
  name: string
  parent_id: number | null
  description: string | null
  sort_order: number
  created_at: string
  updated_at: string
  children?: CategoryInfo[]
  material_count?: number
}

// 分类列表响应
export interface CategoryList {
  items: CategoryInfo[]
  total: number
}

// 树形结构的分类节点
export interface CategoryTreeNode extends CategoryInfo {
  children: CategoryTreeNode[]
  isExpanded?: boolean
  level?: number
  path?: string[]
}

// 分类操作状态
export interface CategoryState {
  // 分类数据
  categories: CategoryInfo[]
  categoryTree: CategoryTreeNode[]

  // 当前选中分类
  selectedCategoryId: number | null

  // 加载状态
  loading: boolean

  // 错误信息
  error: string | null

  // 分页相关
  pagination: {
    page: number
    pageSize: number
    total: number
  }
}

// 分类操作类型
export type CategoryAction = 'create' | 'edit' | 'delete' | 'move'

// 分类对话框数据
export interface CategoryDialogData {
  visible: boolean
  mode: CategoryAction
  category?: CategoryInfo
  parentId?: number | null
}