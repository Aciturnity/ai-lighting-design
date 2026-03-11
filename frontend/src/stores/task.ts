import { defineStore } from 'pinia'

export interface TaskItem {
  taskId: string
  sourceNoteId: string
  sourceNoteTitle: string
  sourceNoteCover: string
  createdAt: number
  status?: string // 'PENDING' | 'STARTED' | 'PROGRESS' | 'SUCCESS' | 'FAILURE'
}

export const useTaskStore = defineStore('task', {
  state: () => ({
    // 兼容旧代码，仍然保留 taskId 字段指向最近的一个任务，但主要逻辑迁移到 taskList
    taskId: localStorage.getItem('taskId') || '',
    sourceNoteId: localStorage.getItem('sourceNoteId') || '',
    sourceNoteTitle: localStorage.getItem('sourceNoteTitle') || '',
    sourceNoteCover: localStorage.getItem('sourceNoteCover') || '',
    
    // 新增任务列表
    taskList: JSON.parse(localStorage.getItem('taskList') || '[]') as TaskItem[]
  }),
  actions: {
    // 兼容旧方法，同时添加到列表
    setTaskId(id: string) {
      this.taskId = id
      localStorage.setItem('taskId', id)
    },
    setSourceNote(payload: { id: string; title?: string; cover?: string }) {
      this.sourceNoteId = payload.id || ''
      this.sourceNoteTitle = payload.title || ''
      this.sourceNoteCover = payload.cover || ''
      localStorage.setItem('sourceNoteId', this.sourceNoteId)
      localStorage.setItem('sourceNoteTitle', this.sourceNoteTitle)
      localStorage.setItem('sourceNoteCover', this.sourceNoteCover)
    },
    
    // 新增：添加任务
    addTask(task: TaskItem) {
      // 避免重复添加相同ID的任务
      if (this.taskList.some(t => t.taskId === task.taskId)) return
      
      // 添加到开头
      this.taskList.unshift(task)
      this.persistTaskList()
      
      // 更新当前选中的任务（兼容旧逻辑）
      this.setTaskId(task.taskId)
      this.setSourceNote({
        id: task.sourceNoteId,
        title: task.sourceNoteTitle,
        cover: task.sourceNoteCover
      })
    },
    
    // 新增：移除任务
    removeTask(taskId: string) {
      this.taskList = this.taskList.filter(t => t.taskId !== taskId)
      this.persistTaskList()
      
      // 如果移除的是当前选中的任务，重置选中状态为列表第一个或空
      if (this.taskId === taskId) {
        if (this.taskList.length > 0) {
          const next = this.taskList[0]
          this.setTaskId(next.taskId)
          this.setSourceNote({
            id: next.sourceNoteId,
            title: next.sourceNoteTitle,
            cover: next.sourceNoteCover
          })
        } else {
          this.clearTaskId()
          this.clearSourceNote()
        }
      }
    },
    
    persistTaskList() {
      localStorage.setItem('taskList', JSON.stringify(this.taskList))
    },

    clearTaskId() {
      this.taskId = ''
      localStorage.removeItem('taskId')
    },
    clearSourceNote() {
      this.sourceNoteId = ''
      this.sourceNoteTitle = ''
      this.sourceNoteCover = ''
      localStorage.removeItem('sourceNoteId')
      localStorage.removeItem('sourceNoteTitle')
      localStorage.removeItem('sourceNoteCover')
    }
  }
})
