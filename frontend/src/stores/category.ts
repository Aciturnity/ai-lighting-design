/**
 * 分类状态管理
 */

import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import {
  getCategories,
  getCategoryById,
  createCategory,
  updateCategory,
  deleteCategory
} from '@/api/category'
import {
  buildCategoryTree,
  findCategoryNode,
  updateCategoryNode,
  deleteCategoryNode,
  addCategoryNode,
  moveCategoryNode,
  validateCategoryMove
} from '@/services/category'
import type {
  CategoryState,
  CategoryInfo,
  CategoryTreeNode,
  CategoryCreate,
  CategoryUpdate,
  CategoryDialogData
} from '@/types/category'

export const useCategoryStore = defineStore('category', {
  state: (): CategoryState => ({
    categories: [],
    categoryTree: [],
    selectedCategoryId: null,
    loading: false,
    error: null,
    pagination: {
      page: 1,
      pageSize: 20,
      total: 0
    }
  }),

  getters: {
    // 获取当前选中的分类
    selectedCategory(): CategoryInfo | null {
      if (!this.selectedCategoryId) return null
      return this.categories.find(c => c.id === this.selectedCategoryId) || null
    },

    // 获取根级分类
    rootCategories(): CategoryInfo[] {
      return this.categories.filter(c => c.parent_id === null)
    },

    // 获取子分类
    getChildrenCategories: (state) => {
      return (parentId: number | null) => {
        return state.categories.filter(c => c.parent_id === parentId)
      }
    },

    // 根据ID查找分类
    getCategoryById: (state) => {
      return (id: number) => state.categories.find(c => c.id === id) || null
    },

    // 获取分类路径
    getCategoryPath: (state) => {
      return (categoryId: number): CategoryInfo[] => {
        const path: CategoryInfo[] = []
        let currentId: number | null = categoryId

        while (currentId !== null) {
          const category = state.categories.find(c => c.id === currentId)
          if (!category) break
          path.unshift(category)
          currentId = category.parent_id
        }

        return path
      }
    },

    // 检查是否有子分类
    hasChildren: (state) => {
      return (categoryId: number) => {
        return state.categories.some(c => c.parent_id === categoryId)
      }
    }
  },

  actions: {
    // 设置错误信息
    setError(error: string | null) {
      this.error = error
      if (error) {
        ElMessage.error(error)
      }
    },

    // 设置加载状态
    setLoading(loading: boolean) {
      this.loading = loading
    },

    // 设置选中的分类
    setSelectedCategory(categoryId: number | null) {
      this.selectedCategoryId = categoryId
    },

    // 加载分类列表
    async loadCategories(parentId?: number | null) {
      this.setLoading(true)
      this.setError(null)

      try {
        const { data } = await getCategories(parentId)

        if (parentId === undefined || parentId === null) {
          // 加载所有分类时，更新整个分类列表和树
          this.categories = data.items
          this.categoryTree = buildCategoryTree(data.items)
          this.pagination.total = data.total
        }

        return data
      } catch (error: any) {
        this.setError(error.response?.data?.detail || '加载分类失败')
        throw error
      } finally {
        this.setLoading(false)
      }
    },

    // 加载分类详情
    async loadCategoryDetail(categoryId: number) {
      this.setLoading(true)
      this.setError(null)

      try {
        const { data } = await getCategoryById(categoryId)

        // 更新分类列表中的对应项
        const index = this.categories.findIndex(c => c.id === categoryId)
        if (index !== -1) {
          this.categories[index] = data
          // 更新树形结构
          this.categoryTree = buildCategoryTree(this.categories)
        }

        return data
      } catch (error: any) {
        this.setError(error.response?.data?.detail || '加载分类详情失败')
        throw error
      } finally {
        this.setLoading(false)
      }
    },

    // 创建分类
    async createCategory(data: CategoryCreate, parentId?: number | null) {
      this.setLoading(true)
      this.setError(null)

      try {
        const createData = { ...data, parent_id: parentId }
        const { data: newCategory } = await createCategory(createData)

        // 添加到分类列表
        this.categories.push(newCategory)

        // 更新树形结构
        const newTreeNode: CategoryTreeNode = {
          ...newCategory,
          children: [],
          isExpanded: false,
          level: getCategoryLevel(this.categories, newCategory.id)
        }
        this.categoryTree = addCategoryNode(this.categoryTree, parentId ?? null, newTreeNode)

        ElMessage.success('创建分类成功')
        return newCategory
      } catch (error: any) {
        this.setError(error.response?.data?.detail || '创建分类失败')
        throw error
      } finally {
        this.setLoading(false)
      }
    },

    // 更新分类
    async updateCategory(categoryId: number, data: CategoryUpdate) {
      this.setLoading(true)
      this.setError(null)

      try {
        const { data: updatedCategory } = await updateCategory(categoryId, data)

        // 更新分类列表
        const index = this.categories.findIndex(c => c.id === categoryId)
        if (index !== -1) {
          this.categories[index] = updatedCategory

          // 如果移动了父分类，需要重新构建树
          if ('parent_id' in data && data.parent_id !== this.categories[index].parent_id) {
            const parentId = data.parent_id ?? null
            const validation = validateCategoryMove(this.categories, categoryId, parentId)
            if (!validation.valid) {
              throw new Error(validation.message)
            }

            this.categoryTree = moveCategoryNode(this.categoryTree, categoryId, parentId)
          } else {
            // 只更新节点信息
            this.categoryTree = updateCategoryNode(this.categoryTree, categoryId, (node) => ({
              ...node,
              name: updatedCategory.name,
              description: updatedCategory.description,
              sort_order: updatedCategory.sort_order,
              parent_id: updatedCategory.parent_id,
              material_count: updatedCategory.material_count,
              created_at: updatedCategory.created_at,
              updated_at: updatedCategory.updated_at
            }))
          }
        }

        ElMessage.success('更新分类成功')
        return updatedCategory
      } catch (error: any) {
        this.setError(error.response?.data?.detail || '更新分类失败')
        throw error
      } finally {
        this.setLoading(false)
      }
    },

    // 删除分类
    async deleteCategory(categoryId: number) {
      this.setLoading(true)
      this.setError(null)

      try {
        await deleteCategory(categoryId)

        // 从分类列表中删除
        this.categories = this.categories.filter(c => c.id !== categoryId)

        // 从树形结构中删除
        this.categoryTree = deleteCategoryNode(this.categoryTree, categoryId)

        // 如果删除的是当前选中的分类，清空选中状态
        if (this.selectedCategoryId === categoryId) {
          this.setSelectedCategory(null)
        }

        ElMessage.success('删除分类成功')
      } catch (error: any) {
        this.setError(error.response?.data?.detail || '删除分类失败')
        throw error
      } finally {
        this.setLoading(false)
      }
    },

    // 展开或收起分类节点
    toggleCategoryExpanded(categoryId: number) {
      this.categoryTree = updateCategoryNode(this.categoryTree, categoryId, (node) => ({
        ...node,
        isExpanded: !node.isExpanded
      }))
    },

    // 展开所有分类
    expandAllCategories() {
      const expandNodes = (nodes: CategoryTreeNode[]): CategoryTreeNode[] => {
        return nodes.map(node => ({
          ...node,
          isExpanded: true,
          children: expandNodes(node.children)
        }))
      }
      this.categoryTree = expandNodes(this.categoryTree)
    },

    // 收起所有分类
    collapseAllCategories() {
      const collapseNodes = (nodes: CategoryTreeNode[]): CategoryTreeNode[] => {
        return nodes.map(node => ({
          ...node,
          isExpanded: false,
          children: collapseNodes(node.children)
        }))
      }
      this.categoryTree = collapseNodes(this.categoryTree)
    },

    // 搜索分类
    searchCategories(keyword: string): CategoryInfo[] {
      if (!keyword.trim()) {
        return this.categories
      }

      const lowerKeyword = keyword.toLowerCase()
      return this.categories.filter(category =>
        category.name.toLowerCase().includes(lowerKeyword) ||
        (category.description && category.description.toLowerCase().includes(lowerKeyword))
      )
    }
  }
})

// 辅助函数：获取分类层级深度
function getCategoryLevel(categories: CategoryInfo[], categoryId: number, currentLevel: number = 0): number {
  const category = categories.find(c => c.id === categoryId)
  if (!category || category.parent_id === null) {
    return currentLevel
  }
  return getCategoryLevel(categories, category.parent_id, currentLevel + 1)
}