<template>
  <div class="min-h-screen bg-transparent">
    <!-- 顶部标题区域 -->
    <div class="header-section">

    </div>

    <!-- 主要内容区域 -->
    <div class="main-content">
      <!-- 采集输入区域 -->
      <div class="collect-section">
        <el-card
          class="collect-card card bg-base-100 shadow-xl"
          shadow="hover"
          :body-style="{ padding: '32px' }"
        >
          <template #header>
            <div class="flex items-center space-x-2">
              <el-icon class="text-indigo-500 text-xl"><Collection /></el-icon>
              <span class="text-lg font-semibold text-gray-700">数据采集配置</span>
            </div>
          </template>

          <div class="space-y-6">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-2">
                小红书笔记链接
                <span class="text-indigo-500">*</span>
              </label>
              <el-input
                v-model="urlInput"
                type="textarea"
                :autosize="{ minRows: 12, maxRows: 20 }"
                placeholder="请粘贴小红书笔记链接，每行一个，支持批量输入"
                class="collect-textarea"
                clearable
                show-word-limit
                :maxlength="5000"
              />
            </div>

            <!-- 操作按钮：右下角（文本框外） -->
            <div class="flex items-center justify-between pt-4">
              <div>
                <span v-if="urlInput" class="badge badge-info badge-outline">
                  共 {{ validUrlCount }} 个有效链接
                </span>
              </div>
              <div class="flex items-center space-x-3">
                <el-button
                  type="primary"
                  size="large"
                  class="collect-btn btn btn-primary"
                  @click="handleCollect"
                  :loading="isCollecting"
                >
                  <template #icon>
                    <el-icon><Operation /></el-icon>
                  </template>
                  {{ isCollecting ? '采集中...' : '开始采集' }}
                </el-button>
                <el-button
                  size="large"
                  class="clear-btn btn btn-outline"
                  @click="clearInput"
                  :disabled="!urlInput"
                >
                  <template #icon>
                    <el-icon><Delete /></el-icon>
                  </template>
                  清空
                </el-button>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 采集结果区域 -->
      <div class="results-section">
        <el-card
          class="results-card card bg-base-100 shadow-xl"
          shadow="hover"
          :body-style="{ padding: '0' }"
        >
          <template #header>
            <div class="flex items-center justify-between">
              <div class="flex items-center space-x-2">
                <el-icon class="text-green-500 text-xl"><DataAnalysis /></el-icon>
                <span class="text-lg font-semibold text-gray-700">采集结果</span>
                <el-badge :value="notesList.length" type="success" />
              </div>

              <div class="flex items-center space-x-3">
                <el-tag v-if="notesList.length > 0" type="success" size="small" class="badge badge-success badge-outline">
                  最新采集：{{ latestCollectTime }}
                </el-tag>
                <el-button
                  size="small"
                  @click="clearResults"
                  :disabled="notesList.length === 0"
                >
                  清空结果
                </el-button>
              </div>
            </div>
          </template>

          <!-- 表格内容 -->
          <div class="p-6">
            <el-table
              :data="notesList"
              stripe
              border
              style="width: 100%"
              :row-class-name="tableRowClassName"
              class="rounded-xl ring-1 ring-indigo-50"
            >
              <el-table-column label="封面" width="140" align="center">
                <template #default="{ row }">
                  <div class="image-container">
                    <el-image
                      :src="row.images?.[0]?.url"
                      fit="cover"
                      class="note-cover"
                      :preview-src-list="getPreviewList(row.images)"
                      :preview-teleported="true"
                    >
                      <template #error>
                        <div class="image-placeholder">
                          <el-icon size="24"><Picture /></el-icon>
                          <span class="text-xs mt-1">无封面</span>
                        </div>
                      </template>
                    </el-image>
                    <el-tag
                      v-if="row.images?.length > 1"
                      size="small"
                      type="info"
                      class="image-count"
                    >
                      +{{ row.images.length - 1 }}
                    </el-tag>
                  </div>
                </template>
              </el-table-column>

              <el-table-column prop="title" label="标题" min-width="280" show-overflow-tooltip>
                <template #default="{ row }">
                  <div class="title-cell">
                    <h4 class="font-medium text-gray-800 line-clamp-2">{{ row.title || '暂无标题' }}</h4>
                    <p v-if="row.desc" class="text-sm text-gray-500 mt-1 line-clamp-2">{{ row.desc }}</p>
                  </div>
                </template>
              </el-table-column>

              <el-table-column label="作者信息" min-width="100">
                <template #default="{ row }">
                  <div class="author-cell">
                    <el-tag type="primary" size="small" class="author-tag">
                      {{ row.author || '未知作者' }}
                    </el-tag>
                    <div v-if="row.stats" class="text-xs text-gray-500 mt-1 stats">
                      <span class="stat-item"><span>👍</span><span>{{ formatNumber(row.stats.likes) }}</span></span>
                      <span class="stat-item"><span>⭐</span><span>{{ formatNumber(row.stats.favorites) }}</span></span>
                      <span class="stat-item"><span>💬</span><span>{{ formatNumber(row.stats.comments) }}</span></span>
                    </div>
                  </div>
                </template>
              </el-table-column>

              <el-table-column label="图片数量" width="100" align="center">
                <template #default="{ row }">
                  <el-badge
                    :value="row.images?.length || 0"
                    :type="getBadgeType(row.images?.length || 0)"
                  />
                </template>
              </el-table-column>

              <el-table-column label="采集时间" width="160">
                <template #default="{ row }">
                  <span class="text-sm text-gray-600">{{ formatTime(row.collect_time) }}</span>
                </template>
              </el-table-column>

              <el-table-column label="操作" width="160" fixed="right">
                <template #default="{ row }">
                  <div class="action-cell">
                    <el-button
                      size="small"
                      type="primary"
                      round
                      @click="goProcess(row)"
                      :disabled="isPendingToday(row)"
                    >
                      <template #icon>
                        <el-icon><Edit /></el-icon>
                      </template>
                      添加素材
                    </el-button>
                    <el-link
                      :underline="true"
                      type="primary"
                      :icon="View"
                      @click="viewSource(row)"
                    >
                      跳转笔记
                    </el-link>
                  </div>
                </template>
              </el-table-column>

              <template #empty>
                <div class="py-12">
                  <el-empty
                    description="暂无采集结果"
                    :image-size="120"
                  >
                    <template #description>
                      <p class="text-gray-500 mb-4">还没有采集到任何笔记数据</p>
                      <p class="text-sm text-gray-400">请先在小红书复制笔记链接，然后在上方输入框中粘贴并点击"开始采集"</p>
                    </template>
                    <el-button
                      type="primary"
                      @click="scrollToInput"
                      class="mt-4"
                    >
                      去输入链接
                    </el-button>
                  </el-empty>
                </div>
              </template>
            </el-table>

            
        </div>
      </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import {
  Collection,
  InfoFilled,
  Operation,
  Delete,
  DataAnalysis,
  Picture,
  Edit,
  View
} from '@element-plus/icons-vue'
import { useFissionStore, type FissionNoteRaw, type FissionImageItem } from '@/stores/fission'
import { uploadOriginalMaterials, collectNoteMeta, getNotes, updateNoteStatus, getOriginals } from '@/api/fission'

const router = useRouter()
const store = useFissionStore()
const notesList = ref<FissionNoteRaw[]>([])
const urlInput = ref('')
const isCollecting = ref(false)

// 计算有效链接数量
const validUrlCount = computed(() => {
  const raw = urlInput.value || ''
  const urls = raw
    .split(/\r?\n/)
    .map(u => u.trim())
    .filter(u => !!u)
  return urls.filter(u => /xiaohongshu\.com/.test(u)).length
})

// 最新采集时间
const latestCollectTime = computed(() => {
  if (notesList.value.length === 0) return ''
  const latest = notesList.value[0]
  return formatTime(latest?.collect_time)
})

const reloadNotes = async () => {
  try {
    const { data } = await getNotes()
    const items = data.items || []
    notesList.value = (items || []).map(i => ({
      id : i.id,
      post_id: i.note_id,
      title: i.title || '',
      desc: i.desc || '',
      author: i.author || '',
      source_url: i.source_url || '',
      images: (i.images || []).map(u => ({ url: u })),
      publish_time: i.publish_time,
      stats: i.stats || {},
      collect_time: i.latest_time || '',
      status: i.status || 0
    }))
  } catch (e) {}
}


// 开始执行采集功能-与浏览器交互
const handleCollect = () => {
  const raw = urlInput.value || ''
  const urls = raw
    .split(/\r?\n/)
    .map(u => u.trim())
    .filter(u => !!u)
  if (urls.length === 0) {
    ElMessage.warning('请粘贴小红书笔记链接（可批量）')
    return
  }
  const valid = urls.filter(u => /xiaohongshu\.com/.test(u))
  if (valid.length === 0) {
    ElMessage.warning('没有有效的小红书链接')
    return
  }

  isCollecting.value = true
  valid.forEach(url => {
    window.postMessage({ type: 'COLLECT_NOTE', payload: { url } }, '*')
  })

  ElMessage.success(`已发送 ${valid.length} 条采集请求`)
  // 3秒后停止加载状态
  setTimeout(() => {
    isCollecting.value = false
  }, 3000)
}

const clearInput = () => {
  urlInput.value = ''
}

const clearResults = () => {
  store.clear()
  notesList.value = []
  ElMessage.success('已清空采集结果')
}

const scrollToInput = () => {
  const input = document.querySelector('.collect-textarea textarea')
  if (input) {
    input.scrollIntoView({ behavior: 'smooth' })
  }
}

/// 插件返回的笔记信息
const onPluginMessage = async (e: MessageEvent) => {
  const data = e.data
  if (!data || data.type !== 'COLLECT_NOTE_RESULT') return

  if (data.error) {
    const toMsg = (e: any) => Array.isArray(e) ? e.map(x => (x && (x.msg || x.message)) || String(x)).join('; ') : (e && ((e.response && e.response.data && e.response.data.detail) || e.msg || e.message)) || String(e) || '操作失败'
    ElMessage.error(typeof data.error === 'string' ? data.error : toMsg(data.error))
    return
  }

  const note = data.payload as FissionNoteRaw
  console.info("从插件获取到的笔记信息!!!!!!!!!!!-----", note)
  
  if (!note || !note.post_id) {
    ElMessage.error('采集结果缺少标识')
    return
  }

  const clean = (s: string) => (s || '').replace(/[`\s]/g, '')
  note.source_url = clean(note.source_url)
  note.images = (note.images || []).map((img: FissionImageItem) => ({ url: clean((img && img.url) || '') }))
  try {
    await collectNoteMeta({
      note_id: note.post_id,
      title: note.title,
      desc: note.desc,
      author: note.author,
      source_url: note.source_url,
      publish_time: note.publish_time,
      tags: Array.isArray(note.tags) ? note.tags : [],
      stats: note.stats || {},
      cover_image_url: note.images?.[0]?.url || '',
      latest_collect_time: new Date().toISOString(),
      images: (note.images || []).map(i => i.url).filter(Boolean),
    })
  } catch (e) {}
  await reloadNotes()
  store.addResult(note)
  ElMessage.success('成功采集到 1 条笔记')
}

onMounted(async () => {
  await reloadNotes()
  window.addEventListener('message', onPluginMessage)
})

onBeforeUnmount(() => {
  window.removeEventListener('message', onPluginMessage)
})

const goProcess = async (row: FissionNoteRaw) => {
  store.addPending(row)
  store.setCurrent(row.post_id)
  const image_urls = (row.images ?? [])
    .map(img => img?.url)
    .filter(u => !!u) as string[]
  if (image_urls.length === 0) {
    ElMessage.warning('该笔记无可用图片')
    return
  }
  try {
    try { await updateNoteStatus(row.id, { status: 1 }) } catch (e) {}
    row.status = 1

    const resp = await uploadOriginalMaterials({ note_id: row.post_id, image_urls })
    const success = resp.data.items?.length ?? 0
    const total = image_urls.length
    console.info('上传结果:', resp.data)
    if (success > 0) {
      ElMessage.success(`已收集 ${success}/${total} 张素材图片`)
    } else {
      try {
        const { data: originals } = await getOriginals(row.post_id)
        const existSet = new Set((originals.items || []).map((i: any) => i.original_url).filter(Boolean))
        const presentCount = image_urls.filter(u => existSet.has(u)).length
        console.info('重复判断', { total, presentCount, existSize: existSet.size })
        if (presentCount === total) {
          ElMessage.success('素材已保存过，无需重复添加')
        } else {
          ElMessage.warning('保存失败')
        }
      } catch (e) {
        ElMessage.warning('保存失败')
      }
    }
  } catch (e) {
    ElMessage.error('上传失败，请稍后重试')
  }
  // router.push('/fission/process')
}

const viewSource = (row: FissionNoteRaw) => {
  if (row.source_url) window.open(row.source_url, '_blank')
}

// 工具函数
const formatNumber = (num: number) => {
  if (num >= 10000) return (num / 10000).toFixed(1) + 'w'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'k'
  return num.toString()
}

const formatTime = (time?: string | number) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN', {
    year: 'numeric', 
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const getBadgeType = (count: number) => {
  if (count === 0) return 'info'
  if (count <= 3) return 'success'
  if (count <= 6) return 'warning'
  return 'danger'
}

const getPreviewList = (images?: FissionImageItem[]) => (images ?? []).map((img: FissionImageItem) => img.url)

const tableRowClassName = ({ row }: { row: FissionNoteRaw }) => {
  return row.images?.length > 0 ? 'image-row' : 'no-image-row'
}

const isInPending = (id: string) => !!store.pending.find(n => n.post_id === id)
const isToday = (t?: string | number) => {
  if (!t) return false
  const d = new Date(t)
  const now = new Date()
  return d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate()
}
const isPendingToday = (row: FissionNoteRaw) => row.status == 1
</script>
