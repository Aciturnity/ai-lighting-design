import { defineStore } from 'pinia'

export interface FissionImageItem { url: string }
export interface FissionNoteRaw {
  id: number
  post_id: string
  title: string
  author: string
  source_url: string
  images: FissionImageItem[]
  publish_time?: string
  tags?: string[]
  desc?: string
  stats?: { likes?: number; comments?: number; favorites?: number }
  collect_time?: string | number
  status: number
}

export const useFissionStore = defineStore('fission', {
  state: () => ({
    items: {} as Record<string, FissionNoteRaw>,
    list: [] as FissionNoteRaw[],
    currentId: null as string | null,
    pending: [] as FissionNoteRaw[],
  }),
  getters: {
    current: (s) => (s.currentId ? s.items[s.currentId] : null),
  },
  actions: {
    addResult(note: FissionNoteRaw) {
      this.items[note.post_id] = note
      this.list.unshift(note)
    },
    setCurrent(id: string) {
      this.currentId = id
    },
    clear() {
      this.items = {}
      this.list = []
      this.currentId = null
      this.pending = []
    },
    setPending(notes: FissionNoteRaw[]) {
      this.pending = notes
    },
    addPending(note: FissionNoteRaw) {
      const exists = this.pending.find((n) => n.post_id === note.post_id)
      if (!exists) this.pending.push(note)
    },
    setPendingFromCollected() {
      this.pending = [...this.list]
    },
  },
})

