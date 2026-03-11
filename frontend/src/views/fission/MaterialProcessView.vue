<template>
  <div class="p-6 space-y-6">
    <el-card class="proof-card">
      <div class="flex items-center justify-between">
        <h1 class="text-xl font-semibold proof-text">素材加工</h1>
        <el-button type="primary" @click="goBack" class="collect-btn btn btn-primary">返回采集</el-button>
      </div>
    </el-card>

    <el-card class="proof-card main-card">
      <div class="process-grid">
        <!-- 左侧：源笔记列表 -->
        <div class="col-card card card-compact bg-base-200 shadow-sm">
          <div class="col-header">源笔记列表</div>
          <div class="col-content note-list-container">
            <div
              v-for="n in pendingNotes"
              :key="n.post_id"
              class="note-item"
              :class="{ active: n.post_id === activeId }"
              @click="selectNote(n)"
            >
              <div class="thumb">
                <el-image :src="n.images?.[0]?.url" fit="cover" class="thumb-img" />
              </div>
              <div class="note-meta">
                <div class="note-title">{{ n.title || '无标题' }}</div>
                <div class="note-id">ID: {{ n.post_id }}</div>
              </div>
            </div>
          </div>
        </div>

        <!-- 中间：原始素材 (展示所有图片，撑开高度) -->
        <div class="col-card card card-compact bg-base-200 shadow-sm">
          <div class="col-header">原始素材</div>
          <div class="col-content">
            <div v-if="originalImages.length > 0" class="space-y-3 p-3">
              <div
                v-for="(img, idx) in originalImages"
                :key="img.id || img.url"
                class="asset-item cursor-pointer transition-all duration-200 relative group"
                :class="{ 'ring-2 ring-primary ring-offset-2': selectedImgUrl === img.url }"
                @click="selectImage(img.url, img.id)"
              >
                <template v-if="img.count && img.count > 0">
                  <el-badge :value="img.count" :max="99">
                    <el-image
                      :src="img.url"
                      fit="contain" 
                      class="asset-img"
                    />
                  </el-badge>
                </template>
                <template v-else>
                  <el-image
                    :src="img.url"
                    fit="contain" 
                    class="asset-img"
                  />
                </template>
                <div class="absolute top-1 right-1 hidden group-hover:block z-10 space-x-1">
                  <el-button
                    type="primary"
                    size="small"
                    circle
                    :icon="ZoomIn"
                    @click.stop="openOriginalPreview(idx)"
                  />
                  <el-button
                    type="danger"
                    size="small"
                    circle
                    :icon="Delete"
                    @click.stop="handleDeleteOriginal(img.id)"
                  />
                </div>
              </div>
            </div>
            <div v-else class="p-3 text-gray-400">未选择笔记</div>
            
            <!-- 原始素材上传区域 -->
            <div v-if="activeId" class="p-3 pt-0">
               <el-upload
                  class="original-uploader"
                  drag
                  action="#"
                  multiple
                  :show-file-list="false"
                  :http-request="handleOriginalUpload"
                >
                  <el-icon class="el-icon--upload"><upload-filled /></el-icon>
                  <div class="el-upload__text text-xs">
                     <em>点击或拖拽上传</em>
                  </div>
                </el-upload>
            </div>
          </div>
        </div>

        <!-- 右侧：提示词 & 仿图 -->
        <div class="col-card card card-compact bg-base-200 shadow-sm">
          <div class="col-header">提示词 & 仿图</div>
          <div class="col-content p-4 space-y-6">
            <div v-if="selectedImgUrl" class="space-y-4">
              <!-- 提示词区域 -->
              <div class="prompt-section">
                <div class="text-sm font-medium mb-2 text-gray-700">提示词</div>
                <el-input
                  v-model="promptMap[selectedImgUrl]"
                  type="textarea"
                  :rows="6"
                  class="prompt-input"
                  placeholder="输入提示词"
                />
                <div class="flex justify-end mt-2 space-x-2">
                  <el-button type="success" size="default" @click="runGenerate(selectedImgUrl)" round>豆包调用</el-button>
                  <el-button type="primary" size="default" @click="runModelCall(selectedImgUrl)" :loading="isModelCalling" round>模型调用</el-button>
                </div>
              </div>

              <el-divider />

              <!-- 仿图展示与上传区域 -->
              <div class="imitation-section">
                <div class="text-sm font-medium mb-2 text-gray-700">生图展示</div>
                
                <!-- 仿图列表 -->
                <div class="imitation-grid mt-4 grid grid-cols-6 gap-2">
                  <!-- 上传按钮框 (放在第一个) -->
                  <div class="aspect-square rounded overflow-hidden border border-gray-200 bg-gray-50 flex items-center justify-center">
                    <el-upload
                      class="imitation-uploader w-full h-full"
                      drag
                      action="#"
                      multiple
                      :show-file-list="false"
                      :http-request="handleUpload"
                    >
                      <div class="flex flex-col items-center justify-center h-full w-full">
                        <el-icon class="el-icon--upload text-xl mb-1"><upload-filled /></el-icon>
                        <div class="text-xs el-upload__text"><em>点击或拖拽上传</em></div>
                      </div>
                    </el-upload>
                  </div>

                  <div 
                    v-for="(item, idx) in (imitationMap[selectedImgUrl] || [])" 
                    :key="item.id" 
                    class="imitation-item aspect-square rounded overflow-hidden border border-gray-200 relative group"
                  >
                    <el-image 
                      :src="item.url" 
                      fit="cover" 
                      class="w-full h-full"
                      :hide-on-click-modal="true"
                      :preview-src-list="(imitationMap[selectedImgUrl] || []).map(x => x.url)" 
                      :initial-index="idx"
                      :preview-teleported="true"
                    />
                    <div class="absolute top-1 right-1 hidden group-hover:block z-10">
                      <el-button type="primary" size="small" circle :icon="Star" @click.stop="handleSetAsMain(item.url)" />
                      <el-button type="danger" size="small" circle :icon="Delete" @click.stop="handleDeleteGenerated(item.id)" />
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="text-gray-400 text-center py-10">
              请先在左侧选择一张原始素材图片
            </div>
          </div>
        </div>
      </div>
      <el-image-viewer
        v-if="showOriginalViewer"
        :hide-on-click-modal="true"
        :url-list="originalPreviewUrls"
        :initial-index="originalPreviewIndex"
        @close="showOriginalViewer = false"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useFissionStore } from '@/stores/fission'
import { uploadGenerated, listGenerated, getNotes, getOriginals, uploadGeneratedByUrls, deleteGenerated, updateOriginal, callModelApi, uploadOriginalFile, deleteOriginal } from '@/api/fission'
import { UploadFilled, Delete, ZoomIn, Star } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const store = useFissionStore()
const goBack = () => router.push('/fission/data')

const notesSummary = ref<{ note_id: string; title?: string; cover_image_url?: string }[]>([])
const pendingNotes = computed(() => (notesSummary.value.length > 0 ? notesSummary.value.map(n => ({ post_id: n.note_id, title: n.title, images: n.cover_image_url ? [{ url: n.cover_image_url }] : [] })) : (store.pending && store.pending.length > 0 ? store.pending : [])))
const activeId = ref<string | null>(store.currentId || (pendingNotes.value[0]?.post_id ?? null))

const selectedImgUrl = ref<string>('')
const selectedOriginalId = ref<number | undefined>(undefined)
const originalImages = ref<{ id: number; url: string; count?: number }[]>([])
const promptMap = ref<Record<string, string>>({})
// 仿图数据映射：原始图片URL -> 仿图对象列表
const imitationMap = ref<Record<string, { id: number; url: string }[]>>({})
const doubaoOriginalMap = ref<Record<string, string[]>>({})
const pendingJobMap = ref<Record<string, { originalUrl: string; originalId?: number; prompt: string; noteId?: string }>>({})

const isModelCalling = ref(false)
const showOriginalViewer = ref(false)
const originalPreviewIndex = ref(0)
const originalPreviewUrls = computed(() => originalImages.value.map(i => i.url))
const openOriginalPreview = (idx: number) => {
  originalPreviewIndex.value = idx
  showOriginalViewer.value = true
}

watch(pendingNotes, (val) => {
  if (!activeId.value && val.length > 0) activeId.value = val[0].post_id
})

watch(activeId, async (id) => {
  if (id) store.setCurrent(id)
  originalImages.value = []
  selectedImgUrl.value = ''
  try {
    const { data } = await getOriginals(id as string)
    const items = data.items || []
    originalImages.value = items.map(i => ({ id: i.original_id, url: i.original_url, count: i.generated_count }))
    if (originalImages.value.length > 0) {
      selectedImgUrl.value = originalImages.value[0].url
      selectedOriginalId.value = originalImages.value[0].id
      await loadGeneratedByUrl()
    }
  } catch (e) {}
  initPrompts()
})

// 监听 activeNote 变化，确保 selectedImgUrl 有值
watch(originalImages, (imgs) => {
  if (imgs && imgs.length > 0 && !selectedImgUrl.value) {
    selectedImgUrl.value = imgs[0].url
    selectedOriginalId.value = imgs[0].id
    void loadGeneratedByUrl()
  }
}, { immediate: true })

const initPrompts = () => {
  const map: Record<string, string> = {}
  originalImages.value.forEach((img) => {
    map[img.url] = promptMap.value[img.url] || '     比例【3:4】 【4张】'
  })
  promptMap.value = { ...promptMap.value, ...map }
}

onMounted(async () => {
  try {
    const { data } = await getNotes({status: 1})
    notesSummary.value = data.items || []
  } catch (e) {}
  initPrompts()
  if (activeId.value) {
    try {
      const { data } = await getOriginals(activeId.value)
      const items = (data.items || [])
      originalImages.value = items.map(i => ({ id: i.original_id, url: i.original_url, count: i.generated_count }))
      if (originalImages.value.length > 0 && !selectedImgUrl.value) {
        selectedImgUrl.value = originalImages.value[0].url
        selectedOriginalId.value = originalImages.value[0].id
        await loadGeneratedByUrl()
      }
    } catch (e) {}
  }
})

const selectNote = (n: any) => {
  activeId.value = n.post_id
}

const selectImage = (url: string, id?: number) => {
  selectedImgUrl.value = url
  selectedOriginalId.value = id
  void loadGeneratedByUrl()
}

const runGenerate = (url: string) => {
  const prompt = promptMap.value[url] || ''
  const jobId = `${Date.now()}_${Math.random().toString(36).slice(2)}`
  const ctx = { originalUrl: url, originalId: selectedOriginalId.value, prompt, noteId: activeId.value ?? undefined }
  pendingJobMap.value[jobId] = ctx
  console.info('发起豆包生成任务', { jobId, ctx })
  window.postMessage({ type: 'DOUBAO_UPLOAD', payload: { imageUrl: url, prompt, jobId, noteId: ctx.noteId } }, '*')
  ElMessage.success('已发送到豆包页面进行上传')
}

// 原始素材上传处理
const handleOriginalUpload = async (options: any) => {
  const { file } = options
  if (!activeId.value) {
     ElMessage.warning('请先选择一个源笔记')
     return
  }
  
  try {
    const { data } = await uploadOriginalFile(activeId.value, file)
    // 成功后刷新列表
    const { data: listData } = await getOriginals(activeId.value)
    const items = listData.items || []
    originalImages.value = items.map(i => ({ id: i.original_id, url: i.original_url, count: i.generated_count }))
    
    // 如果是第一张或者当前没有选中，自动选中
    if (data.original_url && (!selectedImgUrl.value)) {
       selectImage(data.original_url, data.original_id)
    }
    ElMessage.success('上传成功')
  } catch(e: any) {
    ElMessage.error(e?.response?.data?.detail || '上传失败')
  }
}

// 删除原始素材
const handleDeleteOriginal = async (id: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这张原始素材吗？如果该素材下有生成的仿图，将无法删除。', '提示', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await deleteOriginal(id)
    ElMessage.success('删除成功')
    
    // 刷新列表
    if (activeId.value) {
       const { data } = await getOriginals(activeId.value)
       const items = data.items || []
       originalImages.value = items.map(i => ({ id: i.original_id, url: i.original_url, count: i.generated_count }))
       
       // 如果删除的是当前选中的，重置选中状态
       if (selectedOriginalId.value === id) {
          selectedImgUrl.value = ''
          selectedOriginalId.value = undefined
          imitationMap.value = {}
          if (originalImages.value.length > 0) {
             selectImage(originalImages.value[0].url, originalImages.value[0].id)
          }
       }
    }
  } catch (e: any) {
    // 仅处理非取消操作且非API错误的异常（API错误已被拦截器处理）
    if (e !== 'cancel' && !e.response) {
       console.error(e)
       ElMessage.error('删除失败')
    }
  }
}

const runModelCall = async (url: string) => {
  if (!url || !selectedOriginalId.value) {
    ElMessage.warning('请选择原始素材')
    return
  }
  const prompt = promptMap.value[url] || ''
  if (!prompt) {
    ElMessage.warning('请输入提示词')
    return
  }
  
  try {
    isModelCalling.value = true
    ElMessage.info('模型调用中，请稍候...')
    const { data } = await callModelApi(url, prompt, selectedOriginalId.value)
    const items = (data.items || []).map(i => ({
      id: i.id,
      url: i.note_generate_37oss_img_url || ''
    })).filter(i => i.url)
    
    const prev = imitationMap.value[url] || []
    imitationMap.value[url] = [...prev, ...items]
    ElMessage.success('模型调用成功并入库')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '模型调用失败')
  } finally {
    isModelCalling.value = false
  }
}

// 仿图上传处理
const handleUpload = async (options: any) => {
  const { file } = options
  
  if (!selectedImgUrl.value) {
    ElMessage.warning('请先选择一个原始素材')
    return
  }
  try {
    const { data } = await uploadGenerated(selectedImgUrl.value, [file], selectedOriginalId.value)
    const items = (data.items || []).map(i => ({
      id: i.id,
      url: i.note_generate_37oss_img_url || ''
    })).filter(i => i.url)
    
    if (!imitationMap.value[selectedImgUrl.value]) {
      imitationMap.value[selectedImgUrl.value] = []
    }
    imitationMap.value[selectedImgUrl.value].push(...items)
    ElMessage.success(`图片 ${file.name} 上传成功`)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '上传失败')
  }
}

async function loadGeneratedByUrl() {
  const id = selectedOriginalId.value
  if (!id) return
  try {
    const { data } = await listGenerated(id)
    const items = (data.items || []).map(i => ({
      id: i.id,
      url: i.note_generate_37oss_img_url || ''
    })).filter(i => i.url)
    imitationMap.value[selectedImgUrl.value] = items
  } catch (e) {}
}


const onDoubaoUploadResult = (e: MessageEvent) => {
  const data: any = (e as any).data
  if (!data || data.type !== 'DOUBAO_UPLOAD_RESULT') return
  if (data.error) {
    const toMsg = (err: any) => Array.isArray(err) ? err.map(x => (x && (x.msg || x.message)) || String(x)).join('; ') : (err && ((err.response && err.response.data && err.response.data.detail) || err.msg || err.message)) || String(err) || '操作失败'
    ElMessage.error(typeof data.error === 'string' ? data.error : toMsg(data.error))
  } else {
    const payload: any = data.payload || {}
    const jobId: string | undefined = payload.jobId
    const urls = Array.from(new Set(((payload && payload.originalUrls) || []) as string[]))
    const ctx = jobId ? pendingJobMap.value[jobId] : undefined

    console.info('收到豆包生成结果', { jobId, urls})

    if (urls.length > 0 && ctx && ctx.originalUrl) {
      doubaoOriginalMap.value[ctx.originalUrl] = urls
          ;(async () => {
            try {
              const resp = await uploadGeneratedByUrls(ctx.originalUrl, urls, ctx.originalId, ctx.prompt, ctx.noteId)
              const items = (resp.data.items || []).map(i => ({
                id: i.id,
                url: i.note_generate_37oss_img_url || ''
              })).filter(i => i.url)
              const prev = imitationMap.value[ctx.originalUrl] || []
              
              // 合并并去重 (按ID)
              const existingIds = new Set(prev.map(i => i.id))
              const newItems = items.filter(i => !existingIds.has(i.id))
              
              imitationMap.value[ctx.originalUrl] = [...prev, ...newItems]
              console.info('入库完成', { jobId, count: newItems.length })
              ElMessage.success('豆包页面上传完成并入库')
            } catch (e: any) {
              console.error('入库失败', { jobId, error: e })
              ElMessage.error(e?.response?.data?.detail || '入库失败')
            } finally {
              if (jobId) delete pendingJobMap.value[jobId]
              await loadGeneratedByUrl()
            }
          })()
    } else {
      ElMessage.success('豆包页面上传完成')
    }
  }
}

const handleSetAsMain = async (url: string) => {
  const id = selectedOriginalId.value
  if (!id) {
    ElMessage.warning('请先选择一个原始素材')
    return
  }
  try {
    await ElMessageBox.confirm('确定将此图片设为主图？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const oldUrl = selectedImgUrl.value
    await updateOriginal(id, { note_original_material_37oss_url_img: url })
    selectedImgUrl.value = url
    const idx = originalImages.value.findIndex(i => i.id === id)
    if (idx >= 0) {
      originalImages.value[idx].url = url
    }
    const prev = imitationMap.value[oldUrl] || []
    imitationMap.value[url] = prev
    if (oldUrl !== url) {
      delete imitationMap.value[oldUrl]
    }
    ElMessage.success('已设为主图')
    await loadGeneratedByUrl()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.detail || '设为主图失败')
    }
  }
}

const handleDeleteGenerated = async (id: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这张仿图吗？', '提示', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await deleteGenerated(id)
    ElMessage.success('删除成功')
    // 刷新列表
    await loadGeneratedByUrl()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  window.addEventListener('message', onDoubaoUploadResult as any)
})

onBeforeUnmount(() => {
  window.removeEventListener('message', onDoubaoUploadResult as any)
})

</script>

<style scoped>
.process-grid {
  display: grid;
  grid-template-columns: 300px 300px 1fr;
  gap: 20px;
  align-items: start; /* 顶部对齐 */
}

.col-card {
  padding: 0;
  display: flex;
  flex-direction: column;
  height: 100%; /* 让卡片填充高度 */
}

.col-header {
  padding: 10px;
  border-bottom: 1px solid var(--el-border-color);
  font-size: 14px;
  color: var(--el-text-color-secondary);
  font-weight: 600;
  background-color: #fff;
}

.col-content {
  /* 移除固定高度，让内容撑开 */
  min-height: 500px;
  background-color: #fff;
}


.note-item {
  display: flex;
  gap: 10px;
  padding: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
  cursor: pointer;
}

.note-item:hover {
  background-color: var(--el-fill-color-light);
}

.note-item.active {
  background: rgba(64, 158, 255, 0.08);
  border-right: 2px solid var(--el-color-primary);
}

.thumb {
  width: 50px;
  height: 50px;
  flex: 0 0 50px;
}

.thumb-img {
  width: 50px;
  height: 50px;
  object-fit: cover;
  border-radius: 4px;
}

.note-meta {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.note-title {
  font-size: 14px;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.note-id {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.asset-item {
  margin-bottom: 12px;
  border: 2px solid transparent;
  border-radius: 6px;
  overflow: hidden;
  transition: all 0.3s;
  /* 限制最大高度，防止图片过高 */
  max-height: 200px; 
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f8f9fa;
}

/* 选中图片样式 */
.asset-item.ring-2 {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 8px rgba(64, 158, 255, 0.2);
}

.asset-img {
  width: 100%;
  height: 100%;
  display: block;
}

.imitation-uploader :deep(.el-upload-dragger) {
  padding: 0;
  height: 100%;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  background-color: transparent;
}
</style>
