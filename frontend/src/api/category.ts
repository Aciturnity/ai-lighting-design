/**
 * 分类相关API调用
 */

import request from '@/utils/request'
import type {
  CategoryCreate,
  CategoryUpdate,
  CategoryInfo,
  CategoryList
} from '@/types/category'

/**
 * 获取分类列表
 * @param parentId 父分类ID，为空则获取所有分类
 * @returns 分类列表
 */
export function getCategories(parentId?: number | null) {
  return request.get<CategoryList>('/categories', {
    params: { parent_id: parentId }
  })
}

/**
 * 获取分类详情
 * @param categoryId 分类ID
 * @returns 分类详情
 */
export function getCategoryById(categoryId: number) {
  return request.get<CategoryInfo>(`/categories/${categoryId}`)
}

/**
 * 创建分类
 * @param data 创建分类数据
 * @returns 创建的分类信息
 */
export function createCategory(data: CategoryCreate) {
  return request.post<CategoryInfo>('/categories', data)
}

/**
 * 更新分类
 * @param categoryId 分类ID
 * @param data 更新数据
 * @returns 更新后的分类信息
 */
export function updateCategory(categoryId: number, data: CategoryUpdate) {
  return request.put<CategoryInfo>(`/categories/${categoryId}`, data)
}

/**
 * 删除分类
 * @param categoryId 分类ID
 * @returns 删除结果
 */
export function deleteCategory(categoryId: number) {
  return request.delete(`/categories/${categoryId}`)
}

/**
 * 获取完整的分类树形结构
 * @returns 完整的分类树
 */
export function getCategoryTree() {
  return request.get<CategoryInfo[]>('/categories/tree')
}