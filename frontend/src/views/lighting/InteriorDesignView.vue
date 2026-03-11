<template>
  <div class="doubao-chat-container">
    <div class="chat-header">
      <div class="header-left">
        <div class="logo">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <path d="M8 14s1.5 2 4 2 4-2 4-2"/>
            <line x1="9" y1="9" x2="9.01" y2="9"/>
            <line x1="15" y1="9" x2="15.01" y2="9"/>
          </svg>
        </div>
        <div class="title-info">
          <h1>室内设计AI助手</h1>
          <span class="subtitle">基于豆包生图API</span>
        </div>
      </div>
      <div class="header-actions">
        <el-button text @click="clearChat">
          <el-icon><Delete /></el-icon>
          清空对话
        </el-button>
        <el-button text @click="showSchemePanel = !showSchemePanel">
          <el-icon><FolderOpened /></el-icon>
          设计方案
        </el-button>
        <el-button text @click="showHistoryPanel = !showHistoryPanel">
          <el-icon><Clock /></el-icon>
          历史对话
        </el-button>
      </div>
    </div>

    <div class="chat-body">
      <div v-if="showHistoryPanel" class="history-panel">
        <div class="panel-header">
          <h3>历史对话</h3>
          <el-button text size="small" @click="showHistoryPanel = false">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <div class="panel-content">
          <div v-if="chatHistory.length === 0" class="empty-history">
            <p>暂无历史对话</p>
          </div>
          <div v-else class="history-list">
            <div 
              v-for="(chat, index) in chatHistory" 
              :key="index"
              class="history-item"
              @click="loadHistoryChat(chat)"
            >
              <div class="history-title">{{ chat.title }}</div>
              <div class="history-time">{{ chat.time }}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="messages-container" ref="messagesContainer">
        <div v-if="messages.length === 0" class="welcome-section">
          <div class="welcome-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707"/>
              <circle cx="12" cy="12" r="4"/>
            </svg>
          </div>
          <h2>欢迎使用室内设计AI助手</h2>
          <p>我可以帮您生成室内灯光设计效果图</p>
          <p class="hint">请从右侧「设计方案」面板选择已保存的设计方案，或直接输入描述</p>
        </div>

        <div v-for="(message, index) in messages" :key="index" class="message-item" :class="message.role">
          <div class="message-avatar">
            <span v-if="message.role === 'user'">我</span>
            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10"/>
              <path d="M8 14s1.5 2 4 2 4-2 4-2"/>
            </svg>
          </div>
          <div class="message-content">
            <div v-if="message.images && message.images.length > 0" class="message-images">
              <el-image
                v-for="(img, imgIndex) in message.images"
                :key="imgIndex"
                :src="img"
                fit="cover"
                class="message-image"
                :preview-src-list="message.images"
                :initial-index="imgIndex"
                :preview-teleported="true"
              />
            </div>
            <div v-if="message.content" class="message-text">{{ message.content }}</div>
            <div v-if="message.generatedImage" class="generated-image-container">
              <el-image
                :src="message.generatedImage"
                fit="contain"
                class="generated-image"
                :preview-src-list="[message.generatedImage]"
                :preview-teleported="true"
              />
              <div class="image-actions">
                <el-button size="small" @click="downloadImage(message.generatedImage)">
                  <el-icon><Download /></el-icon>
                  下载
                </el-button>
                <el-button size="small" @click="useAsReference(message.generatedImage)">
                  <el-icon><Picture /></el-icon>
                  作为参考图
                </el-button>
              </div>
            </div>
            <div v-if="message.loading" class="loading-indicator">
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="dot"></span>
            </div>
          </div>
        </div>
      </div>

      <div v-if="showSchemePanel" class="scheme-panel">
        <div class="panel-header">
          <h3>设计方案</h3>
          <el-button text size="small" @click="showSchemePanel = false">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <div class="panel-content">
          <div v-if="schemeList.length === 0" class="empty-scheme">
            <p>暂无设计方案</p>
            <p class="hint">请在设计方案页面生成后使用</p>
          </div>
          <div v-else class="scheme-list">
            <div 
              v-for="scheme in schemeList" 
              :key="scheme.id"
              class="scheme-item"
              :class="{ active: selectedScheme?.id === scheme.id }"
              @click="selectScheme(scheme)"
            >
              <div class="scheme-name">{{ scheme.filename.replace('_design_result.json', '').replace(/_/g, ' ') }}</div>
              <div class="scheme-date">{{ scheme.created_at?.split('T')[0] || '' }}</div>
              <div class="scheme-info">
                <span>{{ scheme.region_count }} 个区域</span>
                <span>¥{{ scheme.total_budget?.toLocaleString() }}</span>
              </div>
              <div v-if="scheme.fixture_images && scheme.fixture_images.length > 0" class="scheme-images">
                <img v-for="(img, idx) in scheme.fixture_images.slice(0, 4)" :key="idx" :src="img" class="scheme-thumb" @error="handleImageError" />
              </div>
            </div>
          </div>
          <el-button 
            v-if="selectedScheme" 
            type="primary" 
            size="small" 
            class="use-scheme-btn"
            @click="useSchemePrompt"
          >
            使用此方案生成
          </el-button>
        </div>
      </div>
    </div>

    <div class="input-area">
      <div v-if="previewImages.length > 0" class="preview-images">
        <div v-for="(img, index) in previewImages" :key="index" class="preview-item">
          <img :src="img" />
          <el-button class="remove-btn" circle size="small" @click="removePreviewImage(index)">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </div>
      
      <div class="input-row">
        <el-upload
          ref="uploadRef"
          :show-file-list="false"
          :before-upload="handleImageUpload"
          accept="image/*"
          multiple
        >
          <el-button circle class="upload-btn">
            <el-icon><Picture /></el-icon>
          </el-button>
        </el-upload>
        
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="1"
          :autosize="{ minRows: 1, maxRows: 4 }"
          placeholder="描述您想要的室内设计效果，或上传参考图片..."
          @keydown.enter.exact.prevent="sendMessage"
        />
        
        <el-button 
          type="primary" 
          circle 
          class="send-btn"
          :loading="isGenerating"
          :disabled="!inputText.trim() && previewImages.length === 0"
          @click="sendMessage"
        >
          <el-icon v-if="!isGenerating"><Promotion /></el-icon>
        </el-button>
      </div>
      
      <div class="input-tips">
        <span>按 Enter 发送，Shift + Enter 换行</span>
        <span v-if="previewImages.length > 0">已选择 {{ previewImages.length }} 张图片</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { 
  Delete, 
  FolderOpened, 
  Close, 
  Picture, 
  Download, 
  Promotion,
  Clock
} from '@element-plus/icons-vue'
import { 
  doubaoChatGenerate, 
  listDesignSchemes,
  getDesignScheme,
  generateDoubaoPrompt,
  type ChatMessage,
  type DesignSchemeItem
} from '@/api/lighting'

interface MessageItem extends ChatMessage {
  generatedImage?: string
  loading?: boolean
}

interface HistoryChat {
  title: string
  time: string
  messages: MessageItem[]
}

const messages = ref<MessageItem[]>([])
const inputText = ref('')
const previewImages = ref<string[]>([])
const isGenerating = ref(false)
const messagesContainer = ref<HTMLElement | null>(null)
const uploadRef = ref()

const showSchemePanel = ref(false)
const schemeList = ref<DesignSchemeItem[]>([])
const selectedScheme = ref<DesignSchemeItem | null>(null)
const selectedSchemeData = ref<any>(null)

const showHistoryPanel = ref(false)
const chatHistory = ref<HistoryChat[]>([])

const route = useRoute()

onMounted(async () => {
  await loadSchemes()
  loadHistoryFromStorage()
  
  const schemeName = route.query.scheme_name as string
  if (schemeName) {
    await autoLoadScheme(schemeName)
  }
})

async function autoLoadScheme(schemeName: string) {
  let targetScheme = null
  
  for (const scheme of schemeList.value) {
    const filename = scheme.filename.replace('_design_result.json', '').replace(/-/g, '').replace(/_/g, '')
    const searchName = schemeName.replace(/-/g, '').replace(/_/g, '').replace('方案', '')
    
    if (filename.includes(searchName) || searchName.includes(filename)) {
      targetScheme = scheme
      break
    }
  }
  
  if (targetScheme) {
    await selectScheme(targetScheme)
    showSchemePanel.value = true
    
    setTimeout(async () => {
      await useSchemePrompt()
    }, 500)
    
    ElMessage.success(`已自动加载设计方案: ${schemeName}`)
  } else {
    ElMessage.warning(`未找到设计方案: ${schemeName}，请手动选择`)
    showSchemePanel.value = true
  }
}

async function loadSchemes() {
  try {
    const { data } = await listDesignSchemes()
    schemeList.value = data.schemes || []
  } catch (e) {
    console.error('加载设计方案失败:', e)
  }
}

async function selectScheme(scheme: DesignSchemeItem) {
  selectedScheme.value = scheme
  
  try {
    const { data } = await getDesignScheme(scheme.filename)
    selectedSchemeData.value = data.data
  } catch (e) {
    console.error('加载设计方案详情失败:', e)
  }
}

async function useSchemePrompt() {
  if (!selectedSchemeData.value) {
    ElMessage.warning('请先选择一个设计方案')
    return
  }
  
  try {
    const { data } = await generateDoubaoPrompt(selectedSchemeData.value)
    inputText.value = data.prompt
    
    const fixtureImages: string[] = []
    const finalDesign = selectedSchemeData.value?.final_design || selectedSchemeData.value
    const designScheme = finalDesign?.["最终设计方案"] || finalDesign
    
    for (const regionName in designScheme) {
      const regionData = designScheme[regionName]
      if (regionName !== "项目总预算（元）" && regionData?.["推荐灯具"]) {
        for (const fixture of regionData["推荐灯具"]) {
          const file_id = fixture.file_id
          if (file_id) {
            const imgUrl = `/luminaire-images/${file_id}/${file_id}灯具图片.jpg`
            if (!fixtureImages.includes(imgUrl)) {
              fixtureImages.push(imgUrl)
            }
          }
        }
      }
    }
    
    if (fixtureImages.length > 0) {
      previewImages.value = fixtureImages.slice(0, 4)
    }
    
    showSchemePanel.value = false
    ElMessage.success(`已加载设计方案提示词和${fixtureImages.length}张灯具图片`)
  } catch (e) {
    ElMessage.error('生成提示词失败')
  }
}

function handleImageUpload(file: File): boolean {
  const reader = new FileReader()
  reader.onload = (e) => {
    const base64 = e.target?.result as string
    if (previewImages.value.length < 4) {
      previewImages.value.push(base64)
    } else {
      ElMessage.warning('最多上传4张图片')
    }
  }
  reader.readAsDataURL(file)
  return false
}

function removePreviewImage(index: number) {
  previewImages.value.splice(index, 1)
}

async function sendMessage() {
  const text = inputText.value.trim()
  const images = [...previewImages.value]
  
  if (!text && images.length === 0) return
  
  const userMessage: MessageItem = {
    role: 'user',
    content: text,
    images: images.length > 0 ? images : undefined
  }
  messages.value.push(userMessage)
  
  inputText.value = ''
  previewImages.value = []
  
  scrollToBottom()
  
  isGenerating.value = true
  
  const assistantMessage: MessageItem = {
    role: 'assistant',
    content: '正在生成图片，请稍候...',
    loading: true
  }
  messages.value.push(assistantMessage)
  
  scrollToBottom()
  
  try {
    const chatMessages: ChatMessage[] = messages.value
      .filter(m => m.role === 'user')
      .map(m => ({
        role: m.role,
        content: m.content || ''
      }))
    
    const { data } = await doubaoChatGenerate(chatMessages, images)
    
    assistantMessage.loading = false
    assistantMessage.content = '图片生成成功！'
    assistantMessage.generatedImage = data.image_url
    
    saveHistoryToStorage()
    scrollToBottom()
  } catch (e: any) {
    assistantMessage.loading = false
    assistantMessage.content = `生成失败: ${e.response?.data?.detail || e.message || '未知错误'}`
    ElMessage.error('图片生成失败')
  } finally {
    isGenerating.value = false
  }
}

function clearChat() {
  if (messages.value.length > 0) {
    saveHistoryToStorage()
  }
  messages.value = []
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

async function downloadImage(url: string) {
  try {
    const link = document.createElement('a')
    link.href = url
    link.download = `design-${Date.now()}.png`
    link.target = '_blank'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (e) {
    ElMessage.error('下载失败')
  }
}

function useAsReference(url: string) {
  if (previewImages.value.length < 4) {
    previewImages.value.push(url)
    ElMessage.success('已添加为参考图片')
  } else {
    ElMessage.warning('最多上传4张图片')
  }
}

function saveHistoryToStorage() {
  if (messages.value.length === 0) return
  
  const userMessages = messages.value.filter(m => m.role === 'user')
  if (userMessages.length === 0) return
  
  const title = userMessages[0].content?.slice(0, 30) || '新对话'
  const time = new Date().toLocaleString()
  
  const history: HistoryChat = {
    title,
    time,
    messages: [...messages.value]
  }
  
  const stored = localStorage.getItem('interior_design_chat_history')
  let histories: HistoryChat[] = stored ? JSON.parse(stored) : []
  
  histories.unshift(history)
  
  if (histories.length > 20) {
    histories = histories.slice(0, 20)
  }
  
  localStorage.setItem('interior_design_chat_history', JSON.stringify(histories))
  chatHistory.value = histories
}

function loadHistoryFromStorage() {
  const stored = localStorage.getItem('interior_design_chat_history')
  if (stored) {
    chatHistory.value = JSON.parse(stored)
  }
}

function loadHistoryChat(chat: HistoryChat) {
  messages.value = [...chat.messages]
  showHistoryPanel.value = false
  scrollToBottom()
  ElMessage.success('已加载历史对话')
}

function handleImageError(e: Event) {
  const target = e.target as HTMLImageElement
  target.style.display = 'none'
}
</script>

<style scoped>
.doubao-chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 60px);
  background: #f7f8fa;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: white;
  border-bottom: 1px solid #e8e8e8;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.logo svg {
  width: 20px;
  height: 20px;
  color: white;
}

.title-info h1 {
  font-size: 18px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0;
}

.title-info .subtitle {
  font-size: 12px;
  color: #8c8c8c;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.chat-body {
  flex: 1;
  display: flex;
  overflow: hidden;
  position: relative;
}

.history-panel {
  width: 280px;
  background: white;
  border-right: 1px solid #e8e8e8;
  display: flex;
  flex-direction: column;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #e8e8e8;
}

.panel-header h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
}

.panel-content {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.empty-history,
.empty-scheme {
  text-align: center;
  color: #8c8c8c;
  padding: 40px 0;
}

.empty-scheme .hint {
  font-size: 12px;
  margin-top: 8px;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.history-item {
  padding: 12px;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.history-item:hover {
  border-color: #667eea;
  background: #f0f4ff;
}

.history-title {
  font-size: 14px;
  font-weight: 500;
  color: #1a1a2e;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-time {
  font-size: 12px;
  color: #8c8c8c;
  margin-top: 4px;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.welcome-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}

.welcome-icon {
  width: 80px;
  height: 80px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 24px;
}

.welcome-icon svg {
  width: 40px;
  height: 40px;
  color: white;
}

.welcome-section h2 {
  font-size: 24px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 8px;
}

.welcome-section p {
  font-size: 14px;
  color: #8c8c8c;
  margin: 0 0 12px;
}

.welcome-section .hint {
  font-size: 13px;
  color: #667eea;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  max-width: 800px;
}

.message-item.user {
  flex-direction: row-reverse;
  margin-left: auto;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message-item.user .message-avatar {
  background: #667eea;
  color: white;
  font-size: 14px;
  font-weight: 500;
}

.message-item.assistant .message-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.message-item.assistant .message-avatar svg {
  width: 20px;
  height: 20px;
  color: white;
}

.message-content {
  max-width: 70%;
}

.message-images {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.message-image {
  width: 120px;
  height: 120px;
  border-radius: 8px;
  object-fit: cover;
}

.message-text {
  padding: 12px 16px;
  border-radius: 16px;
  font-size: 14px;
  line-height: 1.6;
}

.message-item.user .message-text {
  background: #667eea;
  color: white;
  border-bottom-right-radius: 4px;
}

.message-item.assistant .message-text {
  background: white;
  color: #1a1a2e;
  border-bottom-left-radius: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.generated-image-container {
  margin-top: 12px;
}

.generated-image {
  max-width: 100%;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.image-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.loading-indicator {
  display: flex;
  gap: 4px;
  padding: 12px 16px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.loading-indicator .dot {
  width: 8px;
  height: 8px;
  background: #667eea;
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.loading-indicator .dot:nth-child(1) { animation-delay: -0.32s; }
.loading-indicator .dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

.scheme-panel {
  width: 320px;
  background: white;
  border-left: 1px solid #e8e8e8;
  display: flex;
  flex-direction: column;
}

.scheme-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.scheme-item {
  padding: 12px;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.scheme-item:hover {
  border-color: #667eea;
}

.scheme-item.active {
  border-color: #667eea;
  background: #f0f4ff;
}

.scheme-name {
  font-size: 14px;
  font-weight: 600;
  color: #1a1a2e;
  margin-bottom: 4px;
}

.scheme-date {
  font-size: 12px;
  color: #8c8c8c;
}

.scheme-info {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #8c8c8c;
  margin-top: 4px;
}

.scheme-images {
  display: flex;
  gap: 4px;
  margin-top: 8px;
}

.scheme-thumb {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  object-fit: cover;
}

.use-scheme-btn {
  width: 100%;
  margin-top: 16px;
}

.input-area {
  background: white;
  border-top: 1px solid #e8e8e8;
  padding: 16px 24px;
}

.preview-images {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.preview-item {
  position: relative;
  width: 80px;
  height: 80px;
}

.preview-item img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 8px;
}

.preview-item .remove-btn {
  position: absolute;
  top: -8px;
  right: -8px;
  width: 20px;
  height: 20px;
  padding: 0;
}

.input-row {
  display: flex;
  align-items: flex-end;
  gap: 12px;
}

.upload-btn {
  flex-shrink: 0;
}

.input-row .el-textarea {
  flex: 1;
}

.input-row :deep(.el-textarea__inner) {
  border-radius: 20px;
  padding: 10px 16px;
  resize: none;
  font-size: 14px;
}

.send-btn {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
}

.input-tips {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #8c8c8c;
  margin-top: 8px;
}
</style>
