/**
 * 分类业务逻辑服务层
 */

import type {
  CategoryInfo,
  CategoryTreeNode,
  CategoryCreate,
  CategoryUpdate
} from '@/types/category'

/**
 * 将扁平的分类列表转换为树形结构
 * @param categories 分类列表
 * @param parentId 父分类ID
 * @returns 树形结构
 */
export function buildCategoryTree(
  categories: CategoryInfo[],
  parentId: number | null = null
): CategoryTreeNode[] {
  return categories
    .filter(category => category.parent_id === parentId)
    .map(category => ({
      ...category,
      children: buildCategoryTree(categories, category.id),
      isExpanded: false,
      level: getCategoryLevel(categories, category.id)
    }))
}

/**
 * 获取分类的层级深度
 * @param categories 分类列表
 * @param categoryId 分类ID
 * @param currentLevel 当前层级
 * @returns 层级深度
 */
export function getCategoryLevel(
  categories: CategoryInfo[],
  categoryId: number,
  currentLevel: number = 0
): number {
  const category = categories.find(c => c.id === categoryId)
  if (!category || category.parent_id === null) {
    return currentLevel
  }
  return getCategoryLevel(categories, category.parent_id, currentLevel + 1)
}

/**
 * 获取分类的完整路径
 * @param categories 分类列表
 * @param categoryId 分类ID
 * @returns 路径数组
 */
export function getCategoryPath(
  categories: CategoryInfo[],
  categoryId: number
): CategoryInfo[] {
  const path: CategoryInfo[] = []
  let currentId: number | null = categoryId

  while (currentId !== null) {
    const category = categories.find(c => c.id === currentId)
    if (!category) break
    path.unshift(category)
    currentId = category.parent_id
  }

  return path
}

/**
 * 查找分类节点
 * @param tree 树形结构
 * @param categoryId 分类ID
 * @returns 找到的节点
 */
export function findCategoryNode(
  tree: CategoryTreeNode[],
  categoryId: number
): CategoryTreeNode | null {
  for (const node of tree) {
    if (node.id === categoryId) {
      return node
    }
    if (node.children.length > 0) {
      const found = findCategoryNode(node.children, categoryId)
      if (found) return found
    }
  }
  return null
}

/**
 * 更新树形结构中的节点
 * @param tree 树形结构
 * @param categoryId 分类ID
 * @param updater 更新函数
 * @returns 更新后的树
 */
export function updateCategoryNode(
  tree: CategoryTreeNode[],
  categoryId: number,
  updater: (node: CategoryTreeNode) => CategoryTreeNode
): CategoryTreeNode[] {
  return tree.map(node => {
    if (node.id === categoryId) {
      return updater(node)
    }
    if (node.children.length > 0) {
      return {
        ...node,
        children: updateCategoryNode(node.children, categoryId, updater)
      }
    }
    return node
  })
}

/**
 * 从树形结构中删除节点
 * @param tree 树形结构
 * @param categoryId 分类ID
 * @returns 删除后的树
 */
export function deleteCategoryNode(
  tree: CategoryTreeNode[],
  categoryId: number
): CategoryTreeNode[] {
  return tree
    .filter(node => node.id !== categoryId)
    .map(node => ({
      ...node,
      children: deleteCategoryNode(node.children, categoryId)
    }))
}

/**
 * 向树形结构中添加节点
 * @param tree 树形结构
 * @param parentId 父分类ID
 * @param newNode 新节点
 * @returns 添加后的树
 */
export function addCategoryNode(
  tree: CategoryTreeNode[],
  parentId: number | null,
  newNode: CategoryTreeNode
): CategoryTreeNode[] {
  if (parentId === null) {
    return [...tree, newNode]
  }

  return tree.map(node => {
    if (node.id === parentId) {
      return {
        ...node,
        children: [...node.children, newNode]
      }
    }
    if (node.children.length > 0) {
      return {
        ...node,
        children: addCategoryNode(node.children, parentId, newNode)
      }
    }
    return node
  })
}

/**
 * 移动节点到新的父分类下
 * @param tree 树形结构
 * @param categoryId 分类ID
 * @param newParentId 新父分类ID
 * @returns 移动后的树
 */
export function moveCategoryNode(
  tree: CategoryTreeNode[],
  categoryId: number,
  newParentId: number | null
): CategoryTreeNode[] {
  // 先删除节点
  const treeWithoutNode = deleteCategoryNode(tree, categoryId)
  // 找到要移动的节点
  const nodeToMove = findCategoryNode(tree, categoryId)

  if (!nodeToMove) {
    return tree
  }

  // 更新节点的父分类ID
  const updatedNode = { ...nodeToMove, parent_id: newParentId }

  // 添加到新的位置
  return addCategoryNode(treeWithoutNode, newParentId, updatedNode)
}

/**
 * 验证分类操作是否合法
 * @param categories 分类列表
 * @param categoryId 分类ID
 * @param newParentId 新父分类ID
 * @returns 验证结果
 */
export function validateCategoryMove(
  categories: CategoryInfo[],
  categoryId: number,
  newParentId: number | null
): { valid: boolean; message?: string } {
  if (newParentId !== null && categoryId === newParentId) {
    return { valid: false, message: '不能移动到自己下面' }
  }

  if (newParentId === null) {
    return { valid: true }
  }

  const childrenMap = new Map<number | null, number[]>()
  for (const c of categories) {
    const key = c.parent_id ?? null
    const arr = childrenMap.get(key) || []
    arr.push(c.id)
    childrenMap.set(key, arr)
  }

  const stack: number[] = [...(childrenMap.get(categoryId) || [])]
  while (stack.length) {
    const id = stack.pop() as number
    if (id === newParentId) {
      return { valid: false, message: '不能移动到自己的子分类下' }
    }
    const kids = childrenMap.get(id) || []
    for (const k of kids) stack.push(k)
  }

  return { valid: true }
}
