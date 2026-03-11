<template>
  <div class="data-collect-page">
    <div class="page-header">
      <h1 class="page-title">数据采集与处理</h1>
      <p class="page-subtitle">从DIALux灯具库采集产品数据，进行PDF解析、数据结构化和图像分类</p>
    </div>

    <el-steps :active="currentStep" finish-status="success" align-center class="steps-container">
      <el-step title="网页爬虫" description="采集产品数据" />
      <el-step title="PDF解析" description="OCR识别文档" />
      <el-step title="数据提取" description="LLM结构化" />
      <el-step title="图像分类" description="CLIP智能分类" />
    </el-steps>

    <div class="collect-content">
      <el-tabs v-model="activeTab" type="border-card">
        <el-tab-pane label="网页爬虫采集" name="spider">
          <el-card class="config-card">
            <template #header>
              <div class="card-header">
                <span>爬虫配置</span>
                <el-tag type="info">Selenium WebDriver</el-tag>
              </div>
            </template>
            
            <el-form :model="spiderConfig" label-width="120px">
              <el-form-item label="数据源URL">
                <el-input v-model="spiderConfig.source_url" placeholder="DIALux灯具库URL">
                  <template #prepend>
                    <el-icon><Link /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="最大页数">
                <el-input-number v-model="spiderConfig.max_pages" :min="1" :max="1000" />
                <span class="ml-2 text-gray-500">设置为空则采集所有页面</span>
              </el-form-item>
              
              <el-form-item label="采集内容">
                <el-checkbox-group v-model="spiderConfig.content_types">
                  <el-checkbox label="pdf">PDF文档</el-checkbox>
                </el-checkbox-group>
              </el-form-item>

              <el-form-item label="输出目录">
                <el-input v-model="spiderConfig.output_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('spider_output')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
            </el-form>
            
            <div class="action-buttons">
              <el-button type="primary" @click="startSpider" :loading="spiderRunning">
                <el-icon><VideoPlay /></el-icon>
                开始采集
              </el-button>
              <el-button @click="stopSpider" :disabled="!spiderRunning" type="danger">
                <el-icon><VideoPause /></el-icon>
                停止采集
              </el-button>
            </div>
          </el-card>

          <el-card class="status-card mt-4">
            <template #header>
              <div class="card-header">
                <span>采集状态</span>
                <el-tag :type="spiderRunning ? 'warning' : 'success'">
                  {{ spiderRunning ? '采集中' : '空闲' }}
                </el-tag>
              </div>
            </template>
            
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ spiderStatus.total_products }}</div>
                  <div class="stat-label">已采集产品</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ spiderStatus.current_page }}</div>
                  <div class="stat-label">当前页数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-green-500">{{ spiderStatus.success_count }}</div>
                  <div class="stat-label">成功数量</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-red-500">{{ spiderStatus.fail_count }}</div>
                  <div class="stat-label">失败数量</div>
                </div>
              </el-col>
            </el-row>
            
            <el-progress :percentage="spiderStatus.progress" class="mt-4" />
          </el-card>
        </el-tab-pane>

        <el-tab-pane label="PDF文档解析" name="pdf">
          <el-card class="config-card">
            <template #header>
              <div class="card-header">
                <span>PDF解析配置</span>
                <el-tag type="success">MinerU API</el-tag>
              </div>
            </template>
            
            <el-form :model="pdfConfig" label-width="120px">
              <el-form-item label="PDF目录">
                <el-input v-model="pdfConfig.pdf_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('pdf_dir')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="输出目录">
                <el-input v-model="pdfConfig.output_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('pdf_output')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="API Token">
                <el-input v-model="pdfConfig.api_token" type="password" placeholder="MinerU API Token" show-password />
              </el-form-item>
              
              <el-form-item label="解析选项">
                <el-checkbox-group v-model="pdfConfig.options">
                  <el-checkbox label="is_ocr">启用OCR</el-checkbox>
                  <el-checkbox label="enable_formula">公式识别</el-checkbox>
                  <el-checkbox label="enable_table">表格识别</el-checkbox>
                </el-checkbox-group>
              </el-form-item>
              
              <el-form-item label="文档语言">
                <el-select v-model="pdfConfig.language" style="width: 200px">
                  <el-option label="中文" value="ch" />
                  <el-option label="英文" value="en" />
                  <el-option label="中英文混合" value="ch_en" />
                </el-select>
              </el-form-item>
            </el-form>
            
            <div class="action-buttons">
              <el-button type="primary" @click="startPdfParse" :loading="pdfRunning">
                <el-icon><Document /></el-icon>
                开始解析
              </el-button>
              <el-button @click="stopPdfParse" :disabled="!pdfRunning" type="danger">
                <el-icon><VideoPause /></el-icon>
                停止解析
              </el-button>
            </div>
          </el-card>

          <el-card class="status-card mt-4">
            <template #header>
              <div class="card-header">
                <span>解析状态</span>
                <el-tag :type="pdfRunning ? 'warning' : 'success'">
                  {{ pdfRunning ? '解析中' : '空闲' }}
                </el-tag>
              </div>
            </template>
            
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ pdfStatus.total_files }}</div>
                  <div class="stat-label">总文件数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ pdfStatus.processed }}</div>
                  <div class="stat-label">已处理</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-green-500">{{ pdfStatus.success }}</div>
                  <div class="stat-label">成功</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-red-500">{{ pdfStatus.failed }}</div>
                  <div class="stat-label">失败</div>
                </div>
              </el-col>
            </el-row>
            
            <el-progress :percentage="pdfStatus.progress" class="mt-4" />
            
            <div class="current-task mt-4" v-if="pdfStatus.current_file">
              <span class="text-gray-500">当前处理：</span>
              <span>{{ pdfStatus.current_file }}</span>
            </div>
          </el-card>
        </el-tab-pane>

        <el-tab-pane label="数据结构化提取" name="extract">
          <el-card class="config-card">
            <template #header>
              <div class="card-header">
                <span>LLM数据提取配置</span>
                <el-tag type="warning">大语言模型</el-tag>
              </div>
            </template>
            
            <el-form :model="extractConfig" label-width="120px">
              <el-form-item label="Markdown目录">
                <el-input v-model="extractConfig.md_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('extract_md')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="输出目录">
                <el-input v-model="extractConfig.output_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('extract_output')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="LLM模型">
                <el-select v-model="extractConfig.model" style="width: 300px" @change="onModelChange">
                  <el-option label="GPT-4o" value="gpt-4o" />
                  <el-option label="GPT-4o-mini" value="gpt-4o-mini" />
                  <el-option label="DeepSeek-V3" value="deepseek-chat" />
                  <el-option label="Qwen-Max" value="qwen-max" />
                  <el-option label="Qwen-Plus" value="qwen-plus" />
                </el-select>
              </el-form-item>
              
              <el-form-item label="API Key">
                <el-input v-model="extractConfig.api_key" type="password" placeholder="LLM API Key" show-password />
              </el-form-item>
              
              <el-form-item label="API Base URL">
                <el-input v-model="extractConfig.api_base" placeholder="API Base URL (可选)" />
              </el-form-item>
              
              <el-form-item label="提取字段">
                <el-checkbox-group v-model="extractConfig.fields">
                  <el-checkbox label="product_model">产品型号</el-checkbox>
                  <el-checkbox label="brand">品牌</el-checkbox>
                  <el-checkbox label="power">功率</el-checkbox>
                  <el-checkbox label="flux">光通量</el-checkbox>
                  <el-checkbox label="cct">色温</el-checkbox>
                  <el-checkbox label="cri">显色指数</el-checkbox>
                  <el-checkbox label="beam_angle">光束角</el-checkbox>
                  <el-checkbox label="install_method">安装方式</el-checkbox>
                  <el-checkbox label="price">价格</el-checkbox>
                </el-checkbox-group>
              </el-form-item>
            </el-form>
            
            <div class="action-buttons">
              <el-button type="primary" @click="startExtract" :loading="extractRunning">
                <el-icon><MagicStick /></el-icon>
                开始提取
              </el-button>
              <el-button @click="stopExtract" :disabled="!extractRunning" type="danger">
                <el-icon><VideoPause /></el-icon>
                停止提取
              </el-button>
            </div>
          </el-card>

          <el-card class="status-card mt-4">
            <template #header>
              <div class="card-header">
                <span>提取状态</span>
                <el-tag :type="extractRunning ? 'warning' : 'success'">
                  {{ extractRunning ? '提取中' : '空闲' }}
                </el-tag>
              </div>
            </template>
            
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ extractStatus.total_files }}</div>
                  <div class="stat-label">总文件数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ extractStatus.processed }}</div>
                  <div class="stat-label">已处理</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-green-500">{{ extractStatus.success }}</div>
                  <div class="stat-label">成功</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-red-500">{{ extractStatus.failed }}</div>
                  <div class="stat-label">失败</div>
                </div>
              </el-col>
            </el-row>
            
            <el-progress :percentage="extractStatus.progress" class="mt-4" />
          </el-card>
        </el-tab-pane>

        <el-tab-pane label="图像智能分类" name="classify">
          <el-card class="config-card">
            <template #header>
              <div class="card-header">
                <span>CLIP图像分类配置</span>
                <el-tag>OpenAI CLIP</el-tag>
              </div>
            </template>
            
            <el-form :model="classifyConfig" label-width="120px">
              <el-form-item label="图像目录">
                <el-input v-model="classifyConfig.image_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('classify_image')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="输出目录">
                <el-input v-model="classifyConfig.output_dir" placeholder="请选择或输入目录路径" clearable>
                  <template #prepend>
                    <el-icon><FolderOpened /></el-icon>
                  </template>
                  <template #append>
                    <el-button @click="openDirDialog('classify_output')">选择</el-button>
                  </template>
                </el-input>
              </el-form-item>
              
              <el-form-item label="CLIP模型">
                <el-select v-model="classifyConfig.model" style="width: 300px">
                  <el-option label="clip-vit-base-patch32" value="openai/clip-vit-base-patch32" />
                  <el-option label="clip-vit-large-patch14" value="openai/clip-vit-large-patch14" />
                </el-select>
              </el-form-item>
              
              <el-form-item label="置信度阈值">
                <el-slider v-model="classifyConfig.confidence_threshold" :min="0" :max="1" :step="0.05" show-input />
              </el-form-item>
              
              <el-form-item label="分类类别">
                <div class="classify-categories">
                  <el-tag type="primary" class="mr-2">产品外观图</el-tag>
                  <el-tag type="success" class="mr-2">配光曲线图</el-tag>
                  <el-tag type="info">额外图片</el-tag>
                </div>
                <div class="text-gray-500 text-sm mt-2">
                  产品外观图: "a photo of a light product with text descriptions"<br>
                  配光曲线图: "a photo of the luminous intensity distribution curve of a lighting fixture"
                </div>
              </el-form-item>
            </el-form>
            
            <div class="action-buttons">
              <el-button type="primary" @click="startClassify" :loading="classifyRunning">
                <el-icon><PictureFilled /></el-icon>
                开始分类
              </el-button>
              <el-button @click="stopClassify" :disabled="!classifyRunning" type="danger">
                <el-icon><VideoPause /></el-icon>
                停止分类
              </el-button>
            </div>
          </el-card>

          <el-card class="status-card mt-4">
            <template #header>
              <div class="card-header">
                <span>分类状态</span>
                <el-tag :type="classifyRunning ? 'warning' : 'success'">
                  {{ classifyRunning ? '分类中' : '空闲' }}
                </el-tag>
              </div>
            </template>
            
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ classifyStatus.total_images }}</div>
                  <div class="stat-label">总图片数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value">{{ classifyStatus.processed }}</div>
                  <div class="stat-label">已处理</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-blue-500">{{ classifyStatus.product_images }}</div>
                  <div class="stat-label">产品图</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-item">
                  <div class="stat-value text-green-500">{{ classifyStatus.curve_images }}</div>
                  <div class="stat-label">配光曲线</div>
                </div>
              </el-col>
            </el-row>
            
            <el-progress :percentage="classifyStatus.progress" class="mt-4" />
          </el-card>
        </el-tab-pane>
      </el-tabs>

      <el-card class="log-card mt-4">
        <template #header>
          <div class="card-header">
            <span>操作日志</span>
            <el-button text size="small" @click="clearLogs">清空日志</el-button>
          </div>
        </template>
        <div class="log-content">
          <div v-for="(log, index) in logs" :key="index" class="log-item" :class="log.type">
            <span class="log-time">{{ log.time }}</span>
            <span class="log-message">{{ log.message }}</span>
          </div>
        </div>
      </el-card>
    </div>

    <el-dialog v-model="dirDialogVisible" title="选择目录" width="600px">
      <div class="dir-browser">
        <div class="dir-path">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item v-if="dirParentPath">
              <el-button link @click="browseDir(dirParentPath)">..</el-button>
            </el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentDirPath || '根目录' }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="dir-list">
          <div 
            v-for="item in dirList" 
            :key="item.path" 
            class="dir-item"
            :class="{ 'is-dir': item.is_dir }"
            @dblclick="item.is_dir && browseDir(item.path)"
            @click="selectDirItem(item)"
          >
            <el-icon v-if="item.is_dir" class="dir-icon"><FolderOpened /></el-icon>
            <el-icon v-else class="file-icon"><Document /></el-icon>
            <span class="dir-name">{{ item.name }}</span>
          </div>
          <el-empty v-if="dirList.length === 0" description="目录为空" />
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dirDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="confirmDirSelection">确定选择</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { 
  Download, VideoPlay, VideoPause, Link, Document, MagicStick, PictureFilled, FolderOpened
} from '@element-plus/icons-vue'
import {
  getCollectStatus,
  startSpider as apiStartSpider,
  stopSpider as apiStopSpider,
  startPdfParse as apiStartPdfParse,
  stopPdfParse as apiStopPdfParse,
  startExtract as apiStartExtract,
  stopExtract as apiStopExtract,
  startClassify as apiStartClassify,
  stopClassify as apiStopClassify,
  clearCollectLogs as apiClearLogs,
  browseDirectory,
  type CollectLog,
  type DirectoryInfo
} from '@/api/collect'

const activeTab = ref('spider')
const currentStep = ref(0)

const spiderConfig = reactive({
  source_url: 'https://luminaires.dialux.com/zh',
  brand: '',
  max_pages: 10,
  content_types: ['pdf'],
  output_dir: ''
})

const pdfConfig = reactive({
  pdf_dir: '',
  output_dir: '',
  api_token: '',
  options: ['is_ocr', 'enable_formula', 'enable_table'],
  language: 'ch'
})

const extractConfig = reactive({
  md_dir: '',
  output_dir: '',
  model: 'gpt-4o-mini',
  api_key: '',
  api_base: '',
  fields: ['product_model', 'brand', 'power', 'flux', 'cct', 'cri', 'beam_angle']
})

const classifyConfig = reactive({
  image_dir: '',
  output_dir: '',
  model: 'openai/clip-vit-base-patch32',
  confidence_threshold: 0.5
})

const modelConfigMap: Record<string, { api_key: string; api_base: string }> = {
  'qwen-plus': {
    api_key: 'sk-88661c33f20d491295400a4ef2a4cf3b',
    api_base: 'https://dashscope.aliyuncs.com/compatible-mode/v1'
  },
  'qwen-max': {
    api_key: 'sk-88661c33f20d491295400a4ef2a4cf3b',
    api_base: 'https://dashscope.aliyuncs.com/compatible-mode/v1'
  },
  'deepseek-chat': {
    api_key: '',
    api_base: 'https://api.deepseek.com/v1'
  },
  'gpt-4o': {
    api_key: '',
    api_base: 'https://api.openai.com/v1'
  },
  'gpt-4o-mini': {
    api_key: '',
    api_base: 'https://api.openai.com/v1'
  }
}

const onModelChange = (model: string) => {
  const config = modelConfigMap[model]
  if (config) {
    if (config.api_key) {
      extractConfig.api_key = config.api_key
    }
    if (config.api_base) {
      extractConfig.api_base = config.api_base
    }
  }
}

const spiderRunning = ref(false)
const pdfRunning = ref(false)
const extractRunning = ref(false)
const classifyRunning = ref(false)

const spiderStatus = reactive({
  total_products: 0,
  current_page: 0,
  success_count: 0,
  fail_count: 0,
  progress: 0
})

const pdfStatus = reactive({
  total_files: 0,
  processed: 0,
  success: 0,
  failed: 0,
  progress: 0,
  current_file: ''
})

const extractStatus = reactive({
  total_files: 0,
  processed: 0,
  success: 0,
  failed: 0,
  progress: 0
})

const classifyStatus = reactive({
  total_images: 0,
  processed: 0,
  product_images: 0,
  curve_images: 0,
  progress: 0
})

const logs = ref<CollectLog[]>([])

const dirDialogVisible = ref(false)
const currentDirPath = ref('')
const dirParentPath = ref<string | null>(null)
const dirList = ref<DirectoryInfo[]>([])
const selectedDirPath = ref('')
const currentDirTarget = ref('')

let pollTimer: ReturnType<typeof setInterval> | null = null

const openDirDialog = async (target: string) => {
  currentDirTarget.value = target
  dirDialogVisible.value = true
  await browseDir('')
}

const browseDir = async (path: string) => {
  try {
    const res = await browseDirectory(path)
    currentDirPath.value = res.data.current_path
    dirParentPath.value = res.data.parent_path
    dirList.value = res.data.directories.filter(d => d.is_dir)
    selectedDirPath.value = path
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '浏览目录失败')
  }
}

const selectDirItem = (item: DirectoryInfo) => {
  if (item.is_dir) {
    selectedDirPath.value = item.path
  }
}

const confirmDirSelection = () => {
  if (!selectedDirPath.value) {
    ElMessage.warning('请选择一个目录')
    return
  }
  
  switch (currentDirTarget.value) {
    case 'spider_output':
      spiderConfig.output_dir = selectedDirPath.value
      break
    case 'pdf_dir':
      pdfConfig.pdf_dir = selectedDirPath.value
      break
    case 'pdf_output':
      pdfConfig.output_dir = selectedDirPath.value
      break
    case 'extract_md':
      extractConfig.md_dir = selectedDirPath.value
      break
    case 'extract_output':
      extractConfig.output_dir = selectedDirPath.value
      break
    case 'classify_image':
      classifyConfig.image_dir = selectedDirPath.value
      break
    case 'classify_output':
      classifyConfig.output_dir = selectedDirPath.value
      break
  }
  
  dirDialogVisible.value = false
}

const fetchStatus = async () => {
  try {
    const res = await getCollectStatus()
    const data = res.data
    
    spiderRunning.value = data.status.spider_running
    pdfRunning.value = data.status.pdf_running
    extractRunning.value = data.status.extract_running
    classifyRunning.value = data.status.classify_running
    
    Object.assign(spiderStatus, data.status.spider)
    Object.assign(pdfStatus, data.status.pdf)
    Object.assign(extractStatus, data.status.extract)
    Object.assign(classifyStatus, data.status.classify)
    
    logs.value = data.logs
    
    checkAndStopPolling()
    
    const steps = [spiderRunning.value, pdfRunning.value, extractRunning.value, classifyRunning.value]
    currentStep.value = steps.findIndex(s => s) !== -1 ? steps.findIndex(s => s) : 
      (spiderStatus.progress === 100 ? 1 : 
       pdfStatus.progress === 100 ? 2 : 
       extractStatus.progress === 100 ? 3 : 
       classifyStatus.progress === 100 ? 4 : 0)
  } catch (error) {
    console.error('获取状态失败:', error)
  }
}

const startSpider = async () => {
  try {
    startPolling()
    const res = await apiStartSpider({
      source_url: spiderConfig.source_url,
      brand: spiderConfig.brand || undefined,
      max_pages: spiderConfig.max_pages,
      content_types: spiderConfig.content_types,
      output_dir: spiderConfig.output_dir
    })
    ElMessage.success(res.data.message)
    spiderRunning.value = true
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '启动采集失败')
    stopPolling()
  }
}

const stopSpider = async () => {
  try {
    const res = await apiStopSpider()
    ElMessage.warning(res.data.message)
    spiderRunning.value = false
    stopPolling()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '停止采集失败')
  }
}

const startPdfParse = async () => {
  try {
    startPolling()
    const res = await apiStartPdfParse({
      pdf_dir: pdfConfig.pdf_dir,
      output_dir: pdfConfig.output_dir,
      api_token: pdfConfig.api_token,
      options: pdfConfig.options,
      language: pdfConfig.language
    })
    ElMessage.success(res.data.message)
    pdfRunning.value = true
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '启动PDF解析失败')
    stopPolling()
  }
}

const stopPdfParse = async () => {
  try {
    const res = await apiStopPdfParse()
    ElMessage.warning(res.data.message)
    pdfRunning.value = false
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '停止PDF解析失败')
  }
}

const startExtract = async () => {
  try {
    startPolling()
    const res = await apiStartExtract({
      md_dir: extractConfig.md_dir,
      output_dir: extractConfig.output_dir,
      model: extractConfig.model,
      api_key: extractConfig.api_key,
      api_base: extractConfig.api_base,
      fields: extractConfig.fields
    })
    ElMessage.success(res.data.message)
    extractRunning.value = true
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '启动数据提取失败')
    stopPolling()
  }
}

const stopExtract = async () => {
  try {
    const res = await apiStopExtract()
    ElMessage.warning(res.data.message)
    extractRunning.value = false
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '停止数据提取失败')
  }
}

const startClassify = async () => {
  try {
    startPolling()
    const res = await apiStartClassify({
      image_dir: classifyConfig.image_dir,
      output_dir: classifyConfig.output_dir,
      model: classifyConfig.model,
      confidence_threshold: classifyConfig.confidence_threshold
    })
    ElMessage.success(res.data.message)
    classifyRunning.value = true
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '启动图像分类失败')
    stopPolling()
  }
}

const stopClassify = async () => {
  try {
    const res = await apiStopClassify()
    ElMessage.warning(res.data.message)
    classifyRunning.value = false
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '停止图像分类失败')
  }
}

const clearLogs = async () => {
  try {
    await apiClearLogs()
    logs.value = []
    ElMessage.success('日志已清空')
  } catch (error) {
    ElMessage.error('清空日志失败')
  }
}

const startPolling = () => {
  if (pollTimer) return
  pollTimer = setInterval(fetchStatus, 2000)
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const checkAndStopPolling = () => {
  if (!spiderRunning.value && !pdfRunning.value && !extractRunning.value && !classifyRunning.value) {
    stopPolling()
  }
}

onMounted(() => {
  fetchStatus()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style scoped>
.data-collect-page {
  padding: 24px;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 28px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 8px 0;
}

.page-subtitle {
  color: #666;
  margin: 0;
}

.steps-container {
  margin-bottom: 24px;
}

.collect-content {
  margin-top: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.action-buttons {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

.stat-item {
  text-align: center;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 32px;
  font-weight: 600;
  color: #f59e0b;
}

.stat-label {
  font-size: 14px;
  color: #666;
  margin-top: 4px;
}

.log-card {
  margin-top: 16px;
}

.log-content {
  max-height: 200px;
  overflow-y: auto;
  font-family: monospace;
  font-size: 12px;
}

.log-item {
  padding: 4px 0;
  border-bottom: 1px dashed #e5e7eb;
}

.log-item:last-child {
  border-bottom: none;
}

.log-item.success .log-message {
  color: #10b981;
}

.log-item.error .log-message {
  color: #ef4444;
}

.log-item.warning .log-message {
  color: #f59e0b;
}

.log-time {
  color: #9ca3af;
  margin-right: 8px;
}

.classify-categories {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.current-task {
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.dir-browser {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  overflow: hidden;
}

.dir-path {
  padding: 12px;
  background: #f8f9fa;
  border-bottom: 1px solid #e5e7eb;
}

.dir-list {
  max-height: 400px;
  overflow-y: auto;
  padding: 8px;
}

.dir-item {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.dir-item:hover {
  background: #f0f0f0;
}

.dir-item.is-dir {
  color: #409eff;
}

.dir-icon {
  margin-right: 8px;
  font-size: 18px;
}

.file-icon {
  margin-right: 8px;
  font-size: 18px;
  color: #909399;
}

.dir-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
