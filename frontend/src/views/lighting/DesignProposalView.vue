<template>
  <div class="design-proposal-view">
    <div class="page-header">
      <div class="header-content">
        <div class="header-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"/>
          </svg>
        </div>
        <div class="header-text">
          <h1>灯具智能推荐</h1>
          <p>四步流程：设计标准检索 → 初步方案生成 → 灯具产品筛选 → 最终方案输出</p>
        </div>
      </div>
      <div class="header-templates">
        <span class="template-label">模板：</span>
        <button @click="applyTemplate('office')" class="template-btn-header" :class="{ active: activeTemplate === 'office' }">
          办公空间
        </button>
        <button @click="applyTemplate('restaurant')" class="template-btn-header" :class="{ active: activeTemplate === 'restaurant' }">
          餐饮空间
        </button>
        <button @click="applyTemplate('retail')" class="template-btn-header" :class="{ active: activeTemplate === 'retail' }">
          零售空间
        </button>
      </div>
    </div>

    <div class="main-content">
      <div class="sidebar">
        <div class="card">
          <div class="card-header">
            <h2>项目需求输入</h2>
          </div>
          
          <div class="form-group">
            <label class="form-label">项目名称</label>
            <input v-model="projectName" type="text" class="form-input" placeholder="请输入项目名称（可选）" />
          </div>

          <div class="form-group">
            <label class="form-label">功能区域</label>
            <div class="regions-list">
              <div v-for="(region, index) in regions" :key="index" class="region-item">
                <div class="region-header">
                  <span class="region-index">{{ index + 1 }}</span>
                  <input v-model="region.区域名称" type="text" class="form-input region-name" placeholder="区域名称" />
                  <button @click="removeRegion(index)" class="btn-remove" v-if="regions.length > 1">×</button>
                </div>
                <div class="region-fields">
                  <div class="field-row">
                    <label>面积(㎡)</label>
                    <input v-model.number="region.面积" type="number" class="form-input" min="1" />
                  </div>
                  <div class="field-row">
                    <label>高度(m)</label>
                    <input v-model.number="region.高度" type="number" class="form-input" min="2" step="0.1" />
                  </div>
                </div>
              </div>
            </div>
            <button @click="addRegion" class="btn-add-region">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 5v14M5 12h14"/>
              </svg>
              添加区域
            </button>
          </div>

          <div class="form-group">
            <label class="form-label">项目需求</label>
            <div class="needs-list">
              <div v-for="(need, index) in needs" :key="index" class="need-item">
                <input v-model="needs[index]" type="text" class="form-input" placeholder="输入需求描述" />
                <button @click="removeNeed(index)" class="btn-remove-small" v-if="needs.length > 1">×</button>
              </div>
            </div>
            <button @click="addNeed" class="btn-add-need">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 5v14M5 12h14"/>
              </svg>
              添加需求
            </button>
          </div>

          <div class="form-group">
            <label class="form-label">每区域推荐灯具数量</label>
            <input v-model.number="topK" type="number" class="form-input" min="1" max="10" />
          </div>

          <button
            @click="generateDesign"
            :disabled="loading || !isValidInput"
            class="btn-primary btn-large"
          >
            <span v-if="loading" class="btn-loading">
              <svg class="spinner" viewBox="0 0 24 24">
                <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" fill="none" stroke-dasharray="31.4 31.4" stroke-linecap="round"/>
              </svg>
              生成中...
            </span>
            <span v-else>开始生成设计方案</span>
          </button>
        </div>
      </div>

      <div class="content-area">
        <div v-if="!outputLog && !loading" class="empty-state">
          <div class="empty-illustration">
            <svg viewBox="0 0 200 200" fill="none">
              <circle cx="100" cy="100" r="80" fill="url(#gradient)" opacity="0.1"/>
              <circle cx="100" cy="100" r="60" fill="url(#gradient)" opacity="0.2"/>
              <rect x="60" y="70" width="80" height="60" rx="4" stroke="currentColor" stroke-width="3" opacity="0.5"/>
              <path d="M75 90h50M75 105h35M75 120h25" stroke="currentColor" stroke-width="2" opacity="0.3"/>
              <defs>
                <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#667eea"/>
                  <stop offset="100%" stop-color="#764ba2"/>
                </linearGradient>
              </defs>
            </svg>
          </div>
          <h3>开始生成设计方案</h3>
          <p>在左侧输入项目信息，系统将自动执行四步设计流程</p>
          <div class="process-steps">
            <div class="step">
              <span class="step-num">1</span>
              <span class="step-text">检索设计标准</span>
            </div>
            <svg class="step-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M9 5l7 7-7 7"/>
            </svg>
            <div class="step">
              <span class="step-num">2</span>
              <span class="step-text">生成初步方案</span>
            </div>
            <svg class="step-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M9 5l7 7-7 7"/>
            </svg>
            <div class="step">
              <span class="step-num">3</span>
              <span class="step-text">筛选灯具产品</span>
            </div>
            <svg class="step-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M9 5l7 7-7 7"/>
            </svg>
            <div class="step">
              <span class="step-num">4</span>
              <span class="step-text">生成最终方案</span>
            </div>
          </div>
        </div>

        <div v-if="outputLog" class="output-section">
          <div class="output-header">
            <h2>设计流程日志</h2>
            <div class="output-actions">
              <button @click="downloadLog" class="btn-action-small">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
                </svg>
                下载日志
              </button>
              <button @click="resetForm" class="btn-secondary-small">重新生成</button>
            </div>
          </div>
          
          <div class="output-container" ref="outputContainer">
            <pre class="output-log">{{ outputLog }}</pre>
          </div>
        </div>
        
        <div v-if="tableImageUrl && !loading" class="design-table-section">
          <h3>设计方案表格</h3>
          <p class="section-desc">自动生成的灯具推荐清单（点击图片可放大查看）</p>
          <div class="table-image-container" @click="showTableModal = true">
            <img :src="tableImageUrl" alt="设计方案表格" class="table-thumbnail" />
            <div class="image-overlay">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="11" cy="11" r="8"/>
                <path d="M21 21l-4.35-4.35"/>
                <path d="M11 8v6M8 11h6"/>
              </svg>
              <span>点击放大</span>
            </div>
          </div>
          <a :href="tableImageUrl" download class="btn-download-table">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16">
              <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3"/>
            </svg>
            下载表格
          </a>
        </div>

        <div v-if="showTableModal" class="image-modal" @click="showTableModal = false">
          <div class="modal-content" @click.stop>
            <button class="modal-close" @click="showTableModal = false">×</button>
            <img :src="tableImageUrl" alt="设计方案表格" class="modal-image" />
          </div>
        </div>

        <div v-if="finalDesign && !loading" class="result-section">
          <div class="result-header">
            <h2>最终设计方案</h2>
            <div class="result-actions">
              <button @click="downloadResult" class="btn-action">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
                </svg>
                下载JSON
              </button>
            </div>
          </div>

          <div class="budget-summary">
            <div class="budget-item">
              <span class="budget-label">项目总预算</span>
              <span class="budget-value">¥{{ totalBudget.toFixed(2) }}</span>
            </div>
          </div>

          <div class="design-tabs">
            <button 
              v-for="tab in tabs" 
              :key="tab.key"
              @click="activeTab = tab.key"
              class="tab-btn"
              :class="{ active: activeTab === tab.key }"
            >
              {{ tab.label }}
            </button>
          </div>

          <div class="tab-content">
            <div v-if="activeTab === 'final'" class="final-design">
              <div v-for="(regionData, regionName) in finalDesignRegions" :key="regionName" class="region-card">
                <div class="region-card-header">
                  <h3>{{ regionName }}</h3>
                  <span class="region-budget">¥{{ regionData['预算（元）']?.toFixed(2) || '0.00' }}</span>
                </div>
                
                <div class="region-params">
                  <div class="param-row">
                    <span class="param-label">照度要求</span>
                    <span class="param-value">{{ regionData['照度要求'] || regionData['照度要求'] }} lux</span>
                  </div>
                  <div class="param-row">
                    <span class="param-label">功率密度</span>
                    <span class="param-value">{{ regionData['照明功率密度（LPD）W/m²'] }} W/m²</span>
                  </div>
                  <div class="param-row">
                    <span class="param-label">符合标准</span>
                    <span class="param-value small">{{ regionData['符合标准'] }}</span>
                  </div>
                </div>

                <div class="fixture-recommendation" v-if="regionData['推荐灯具']">
                  <h4>推荐灯具</h4>
                  <div v-for="(fixture, idx) in regionData['推荐灯具']" :key="idx" class="fixture-detail">
                    <div class="fixture-model">{{ fixture['产品型号'] }}</div>
                    <div class="fixture-params-grid">
                      <span>功率: {{ fixture['灯具参数']?.['额定光源功率(瓦)'] }}W</span>
                      <span>光通量: {{ fixture['灯具参数']?.['总光通量(流明)'] }}lm</span>
                      <span>色温: {{ fixture['灯具参数']?.['色温(K)'] }}K</span>
                      <span>显指: Ra{{ fixture['灯具参数']?.['显色指数(RA)'] }}</span>
                      <span>单价: ¥{{ fixture['灯具参数']?.['单价(元)'] }}</span>
                      <span>数量: {{ fixture['灯具数量'] }}个</span>
                    </div>
                  </div>
                </div>

                <div class="design-concept">
                  <h4>设计理念</h4>
                  <p>{{ regionData['设计理念'] }}</p>
                </div>
              </div>
            </div>

            <div v-if="activeTab === 'preliminary'" class="preliminary-design">
              <pre>{{ JSON.stringify(preliminaryDesign, null, 2) }}</pre>
            </div>

            <div v-if="activeTab === 'table'" class="table-result">
              <div class="table-container">
                <table class="design-table">
                  <thead>
                    <tr>
                      <th>区域</th>
                      <th>照度</th>
                      <th>LPD</th>
                      <th>推荐灯具</th>
                      <th>功率</th>
                      <th>色温</th>
                      <th>数量</th>
                      <th>预算</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(regionData, regionName) in finalDesignRegions" :key="regionName">
                      <td>{{ regionName }}</td>
                      <td>{{ regionData['照度要求'] }} lux</td>
                      <td>{{ regionData['照明功率密度（LPD）W/m²'] }} W/m²</td>
                      <td>{{ regionData['推荐灯具']?.[0]?.['产品型号'] || '-' }}</td>
                      <td>{{ regionData['推荐灯具']?.[0]?.['灯具参数']?.['额定光源功率(瓦)'] }}W</td>
                      <td>{{ regionData['推荐灯具']?.[0]?.['灯具参数']?.['色温(K)'] }}K</td>
                      <td>{{ regionData['推荐灯具']?.[0]?.['灯具数量'] }}个</td>
                      <td>¥{{ regionData['预算（元）']?.toFixed(2) }}</td>
                    </tr>
                    <tr class="total-row">
                      <td colspan="7" style="text-align: right; font-weight: bold;">项目总预算</td>
                      <td style="font-weight: bold; color: #667eea;">¥{{ totalBudget.toFixed(2) }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div class="image-generation-section" v-if="finalDesignRegions">
            <h3>效果图生成（豆包AI）</h3>
            <p class="section-desc">根据推荐灯具和设计方案，生成室内灯光效果图</p>
            
            <div class="image-form">
              <div class="form-row">
                <div class="form-group">
                  <label class="form-label">房间类型</label>
                  <select v-model="imageRoomType" class="form-select">
                    <option value="office">办公室</option>
                    <option value="living_room">客厅</option>
                    <option value="bedroom">卧室</option>
                    <option value="restaurant">餐厅</option>
                    <option value="retail">零售空间</option>
                  </select>
                </div>
                <div class="form-group">
                  <label class="form-label">参考图片URL（可选）</label>
                  <input v-model="referenceImageUrl" type="text" class="form-input" placeholder="输入参考图片URL" />
                </div>
              </div>
              <button @click="generateImage" :disabled="imageLoading" class="btn-generate">
                <span v-if="imageLoading" class="btn-loading">
                  <svg class="spinner" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" fill="none" stroke-dasharray="31.4 31.4" stroke-linecap="round"/>
                  </svg>
                  生成中...
                </span>
                <span v-else>生成效果图</span>
              </button>
            </div>

            <div v-if="generatedImageUrl" class="generated-image">
              <h4>生成的效果图</h4>
              <img :src="generatedImageUrl" alt="生成的室内设计效果图" />
            </div>
          </div>

          <div class="next-step-section" v-if="finalDesignRegions && Object.keys(finalDesignRegions).length > 0">
            <h3>下一步操作</h3>
            <p class="section-desc">方案已自动保存至灯具方案审核页面</p>
            
            <div class="action-buttons-grid">
              <button @click="goToInteriorDesign" class="btn-action btn-primary-action">
                <svg class="action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/>
                </svg>
                <div class="action-content">
                  <span class="action-title">生成效果图</span>
                  <span class="action-desc">跳转到室内设计生成页面</span>
                </div>
                <svg class="action-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9 5l7 7-7 7"/>
                </svg>
              </button>
              
              <button @click="generateTable" :disabled="tableLoading" class="btn-action btn-table-action">
                <svg class="action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2"/>
                </svg>
                <div class="action-content">
                  <span class="action-title">{{ tableLoading ? '生成中...' : '生成表格' }}</span>
                  <span class="action-desc">导出设计方案表格图片</span>
                </div>
                <svg class="action-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9 5l7 7-7 7"/>
                </svg>
              </button>
              
              <button @click="goToAuditList" class="btn-action btn-secondary-action">
                <svg class="action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/>
                </svg>
                <div class="action-content">
                  <span class="action-title">查看方案列表</span>
                  <span class="action-desc">查看已保存的设计方案</span>
                </div>
                <svg class="action-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M9 5l7 7-7 7"/>
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { saveDesignScheme } from '@/api/lighting'

const router = useRouter()
const API_BASE = '/api/v1'

const projectName = ref('')
const regions = ref([
  { 区域名称: '', 面积: 0, 高度: 0 }
])
const needs = ref([''])
const topK = ref(3)
const loading = ref(false)
const outputLog = ref('')
const finalDesign = ref<any>(null)
const preliminaryDesign = ref<any>(null)
const activeTab = ref('final')
const outputContainer = ref<HTMLElement | null>(null)

const imageRoomType = ref('office')
const referenceImageUrl = ref('')
const imageLoading = ref(false)
const generatedImageUrl = ref('')
const tableImageUrl = ref('')
const tableLoading = ref(false)
const showTableModal = ref(false)
const activeTemplate = ref('')

const tabs = [
  { key: 'final', label: '最终方案' },
  { key: 'preliminary', label: '初步方案' },
  { key: 'table', label: '表格汇总' }
]

const isValidInput = computed(() => {
  return regions.value.every(r => r.区域名称 && r.面积 > 0)
})

const finalDesignRegions = computed(() => {
  if (!finalDesign.value?.['最终设计方案']) return {}
  const design = { ...finalDesign.value['最终设计方案'] }
  delete design['项目总预算（元）']
  return design
})

const totalBudget = computed(() => {
  return finalDesign.value?.['最终设计方案']?.['项目总预算（元）'] || 0
})

const totalArea = computed(() => {
  return regions.value.reduce((sum, r) => sum + (r.面积 || 0), 0)
})

function addRegion() {
  regions.value.push({ 区域名称: '', 面积: 20, 高度: 3 })
}

function removeRegion(index: number) {
  regions.value.splice(index, 1)
}

function addNeed() {
  needs.value.push('')
}

function removeNeed(index: number) {
  needs.value.splice(index, 1)
}

function applyTemplate(type: string) {
  activeTemplate.value = type
  if (type === 'office') {
    regions.value = [
      { 区域名称: '开放式办公区', 面积: 120, 高度: 5 },
      { 区域名称: '会议室', 面积: 30, 高度: 3 },
      { 区域名称: '接待区', 面积: 20, 高度: 5 },
      { 区域名称: '总经理办公室', 面积: 15, 高度: 3 }
    ]
    needs.value = [
      '现代简约风格，符合科技公司年轻化定位',
      '确保办公照度达标',
      '支持智能分区控制，满足不同区域的功能需求（如会议室需支持投影模式、讨论模式等）',
      '预算控制在3.5万元以内'
    ]
  } else if (type === 'restaurant') {
    regions.value = [
      { 区域名称: '用餐区', 面积: 100, 高度: 4 },
      { 区域名称: '包间', 面积: 20, 高度: 3 },
      { 区域名称: '吧台区', 面积: 15, 高度: 3 }
    ]
    needs.value = [
      '温馨舒适的用餐氛围',
      '高显色性灯具展示菜品',
      '可调光控制'
    ]
  } else if (type === 'retail') {
    regions.value = [
      { 区域名称: '展示区', 面积: 80, 高度: 4 },
      { 区域名称: '收银区', 面积: 10, 高度: 3 },
      { 区域名称: '试衣间', 面积: 8, 高度: 3 }
    ]
    needs.value = [
      '突出商品展示效果',
      '高显色性照明',
      '节能环保'
    ]
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (outputContainer.value) {
      outputContainer.value.scrollTop = outputContainer.value.scrollHeight
    }
  })
}

async function generateDesign() {
  if (!isValidInput.value) return
  
  loading.value = true
  outputLog.value = ''
  finalDesign.value = null
  preliminaryDesign.value = null
  tableImageUrl.value = ''
  
  const requirement = {
    名称: projectName.value || undefined,
    功能区域: regions.value,
    需求: needs.value.filter(n => n.trim()),
    每区域推荐灯具数量: topK.value
  }
  
  try {
    const response = await fetch(`${API_BASE}/lighting-intelligent/workflow/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(requirement)
    })
    
    const reader = response.body?.getReader()
    const decoder = new TextDecoder()
    
    if (reader) {
      let buffer = ''
      
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        
        buffer += decoder.decode(value, { stream: true })
        
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              if (data.output) {
                outputLog.value = data.output
                scrollToBottom()
                
                // Parse table image URL in real-time
                if (data.output.includes('TABLE_IMAGE_URL:')) {
                  const tableUrlMatch = data.output.match(/TABLE_IMAGE_URL:(\/api\/v1\/lighting-intelligent\/table\/download\/[^\s]+)/)
                  if (tableUrlMatch) {
                    tableImageUrl.value = tableUrlMatch[1]
                    console.log('解析到表格图片URL:', tableImageUrl.value)
                  }
                }
              }
              if (data.done) {
                break
              }
            } catch (e) {
              // Ignore parse errors
            }
          }
        }
      }
      
      // Parse the final design from output log
      if (outputLog.value) {
        console.log('开始解析最终设计方案，日志长度:', outputLog.value.length)
        console.log('日志内容前500字符:', outputLog.value.substring(0, 500))
        
        try {
          // Try to find the final design JSON in the output
          let jsonStr = ''
          const startMarker = '{"最终设计方案"'
          
          const startIndex = outputLog.value.indexOf(startMarker)
          console.log('找到起始位置:', startIndex)
          
          if (startIndex !== -1) {
            // Find the end of the JSON by counting braces
            let braceCount = 0
            let endIndex = startIndex
            let foundStart = false
            
            for (let i = startIndex; i < outputLog.value.length; i++) {
              if (outputLog.value[i] === '{') {
                braceCount++
                foundStart = true
              } else if (outputLog.value[i] === '}') {
                braceCount--
                if (foundStart && braceCount === 0) {
                  endIndex = i + 1
                  break
                }
              }
            }
            
            jsonStr = outputLog.value.substring(startIndex, endIndex)
            console.log('提取的JSON长度:', jsonStr.length)
            console.log('JSON前200字符:', jsonStr.substring(0, 200))
            
            if (jsonStr) {
              finalDesign.value = JSON.parse(jsonStr)
              console.log('解析到的最终设计方案:', finalDesign.value)
              
              // 自动保存设计方案到室内设计生成页面
              saveDesignToInteriorDesign()
            }
          } else {
            console.log('未匹配到最终设计方案')
          }
        } catch (e) {
          console.error('Failed to parse final design from log:', e)
        }
        
        try {
          const prelimMatch = outputLog.value.match(/\{"初步设计方案"[\s\S]*?\}\s*\}/)
          if (prelimMatch) {
            preliminaryDesign.value = JSON.parse(prelimMatch[0])
          }
        } catch (e) {
          console.error('Failed to parse preliminary design')
        }
        
        // Parse table image URL
        try {
          const tableUrlMatch = outputLog.value.match(/TABLE_IMAGE_URL:(\/api\/v1\/lighting-intelligent\/table\/download\/[^\s]+)/)
          if (tableUrlMatch) {
            tableImageUrl.value = tableUrlMatch[1]
            console.log('解析到表格图片URL:', tableImageUrl.value)
          }
        } catch (e) {
          console.error('Failed to parse table image URL')
        }
      }
    }
    
  } catch (error) {
    console.error('生成失败:', error)
    outputLog.value += '\n\n错误: 设计方案生成失败，请检查后端服务是否正常运行'
  } finally {
    loading.value = false
  }
}

async function generateImage() {
  imageLoading.value = true
  generatedImageUrl.value = ''
  
  try {
    const fixtureIds: number[] = []
    for (const regionName in finalDesignRegions.value) {
      const fixtures = finalDesignRegions.value[regionName]['推荐灯具']
      if (fixtures && fixtures.length > 0 && fixtures[0].product_id) {
        fixtureIds.push(fixtures[0].product_id)
      }
    }
    
    const response = await axios.post(`${API_BASE}/lighting-intelligent/generate-image`, {
      user_requirement: needs.value.join('，'),
      room_type: imageRoomType.value,
      fixture_ids: fixtureIds.length > 0 ? fixtureIds : null,
      reference_image_url: referenceImageUrl.value || null
    })
    
    if (response.data.success && response.data.image_url) {
      generatedImageUrl.value = response.data.image_url
    } else {
      alert(response.data.message || '效果图生成失败')
    }
  } catch (error) {
    console.error('效果图生成失败:', error)
    alert('效果图生成失败，请检查后端服务')
  } finally {
    imageLoading.value = false
  }
}

function resetForm() {
  outputLog.value = ''
  finalDesign.value = null
  preliminaryDesign.value = null
  activeTab.value = 'final'
  generatedImageUrl.value = ''
}

function downloadLog() {
  const blob = new Blob([outputLog.value], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `设计流程日志_${new Date().toISOString().slice(0, 10)}.txt`
  a.click()
  URL.revokeObjectURL(url)
}

function downloadResult() {
  if (!finalDesign.value) return
  
  const blob = new Blob([JSON.stringify(finalDesign.value, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `设计方案_${new Date().toISOString().slice(0, 10)}.json`
  a.click()
  URL.revokeObjectURL(url)
}

function goToInteriorDesign() {
  const designData = {
    requirement: needs.value.join('；') || '',
    regions: regions.value.map(r => ({
      name: r.区域名称,
      area: r.面积,
      type: 'office',
      height: r.高度
    })),
    finalDesign: finalDesignRegions.value,
    totalArea: totalArea.value,
    totalBudget: totalBudget.value
  }
  
  const encodedData = encodeURIComponent(JSON.stringify(designData))
  router.push({
    path: '/lighting/interior',
    query: {
      design_data: encodedData,
      from: 'proposal'
    }
  })
}

function goToAuditList() {
  router.push('/lighting/audit')
}

async function saveDesignToInteriorDesign() {
  if (!finalDesign.value?.['最终设计方案']) {
    return
  }
  
  try {
    const { data } = await saveDesignScheme(finalDesign.value['最终设计方案'])
    console.log('设计方案已自动保存:', data)
    ElMessage.success('设计方案已自动保存到室内设计生成页面')
  } catch (e) {
    console.error('保存设计方案失败:', e)
  }
}

async function generateTable() {
  if (!finalDesignRegions.value || Object.keys(finalDesignRegions.value).length === 0) {
    ElMessage.warning('请先生成设计方案')
    return
  }
  
  tableLoading.value = true
  
  try {
    const finalDesign = {
      "最终设计方案": finalDesignRegions.value
    }
    
    const response = await axios.post(`${API_BASE}/lighting/table/generate`, {
      final_design: finalDesign
    })
    
    if (response.data.success) {
      const tablePath = response.data.table_path
      const filename = tablePath.split(/[/\\]/).pop()
      
      const downloadUrl = `${API_BASE}/lighting/table/download/${filename}`
      
      const link = document.createElement('a')
      link.href = downloadUrl
      link.download = `design_table_${new Date().toISOString().slice(0, 10)}.png`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      
      ElMessage.success('表格已生成并开始下载')
    } else {
      ElMessage.error('表格生成失败')
    }
  } catch (error: any) {
    console.error('生成表格失败:', error)
    ElMessage.error(error.response?.data?.detail || '生成表格失败')
  } finally {
    tableLoading.value = false
  }
}
</script>

<style scoped>
.design-proposal-view {
  min-height: 100vh;
  background: #ffffff;
  display: flex;
  flex-direction: column;
}

.page-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px 40px;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.2);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-icon {
  width: 48px;
  height: 48px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.header-icon svg {
  width: 24px;
  height: 24px;
  color: white;
}

.header-text h1 {
  font-size: 24px;
  font-weight: 700;
  color: white;
  margin: 0;
}

.header-text p {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.85);
  margin: 4px 0 0;
}

.header-templates {
  display: flex;
  gap: 10px;
  align-items: center;
}

.template-label {
  color: rgba(255, 255, 255, 0.9);
  font-size: 14px;
  font-weight: 500;
  margin-right: 4px;
}

.template-btn-header {
  padding: 10px 20px;
  background: rgba(255, 255, 255, 0.15);
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-radius: 10px;
  color: white;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.template-btn-header:hover {
  background: rgba(255, 255, 255, 0.25);
  border-color: rgba(255, 255, 255, 0.5);
}

.template-btn-header.active {
  background: white;
  color: #667eea;
  border-color: white;
}

.main-content {
  display: grid;
  grid-template-columns: minmax(360px, 400px) 1fr;
  gap: 0;
  align-items: stretch;
  flex: 1;
  max-width: 1800px;
  margin: 0 auto;
  width: 100%;
  padding: 0;
  background: #ffffff;
}

.sidebar {
  display: flex;
  flex-direction: column;
  gap: 0;
  position: sticky;
  top: 0;
  height: calc(100vh - 88px);
  overflow-y: auto;
  padding: 0;
  padding-right: 0;
  background: #f8fafc;
  border-right: 1px solid #e2e8f0;
}

.sidebar::-webkit-scrollbar {
  width: 4px;
}

.sidebar::-webkit-scrollbar-track {
  background: transparent;
}

.sidebar::-webkit-scrollbar-thumb {
  background: #cbd5e0;
  border-radius: 4px;
}

.sidebar::-webkit-scrollbar-thumb:hover {
  background: #a0aec0;
}

.card {
  background: white;
  border-radius: 0;
  padding: 20px;
  border: none;
  border-bottom: 1px solid #e2e8f0;
  transition: all 0.3s ease;
}

.card:hover {
  background: #fafbfc;
}

.card-header {
  margin-bottom: 16px;
  padding-bottom: 0;
  border-bottom: none;
}

.card-header h2 {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-header h2::before {
  content: '';
  width: 3px;
  height: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 2px;
}

.form-group {
  margin-bottom: 16px;
}

.form-label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: #475569;
  margin-bottom: 6px;
  letter-spacing: 0.01em;
}

.form-input,
.form-select {
  width: 100%;
  padding: 8px 10px;
  font-size: 13px;
  color: #1e293b;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  outline: none;
}

.form-input:focus,
.form-select:focus {
  border-color: #667eea;
  background: white;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.form-input::placeholder {
  color: #94a3b8;
}

.regions-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 10px;
}

.region-item {
  background: #fafbfc;
  border-radius: 10px;
  padding: 12px;
  border: 1px solid #e2e8f0;
  transition: all 0.3s ease;
}

.region-item:hover {
  border-color: #cbd5e1;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}

.region-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.region-index {
  width: 22px;
  height: 22px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  box-shadow: 0 2px 6px rgba(102, 126, 234, 0.3);
}

.region-name {
  flex: 1;
}

.btn-remove {
  width: 26px;
  height: 26px;
  background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
  color: #dc2626;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 18px;
  line-height: 1;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
}

.btn-remove:hover {
  background: linear-gradient(135deg, #fecaca 0%, #fca5a5 100%);
  transform: scale(1.05);
}

.region-fields {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.field-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.field-row label {
  font-size: 11px;
  color: #64748b;
  font-weight: 600;
}

.field-row .form-input {
  padding: 6px 8px;
  font-size: 13px;
}

.btn-add-region,
.btn-add-need {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 8px;
  background: linear-gradient(135deg, #f0f4ff 0%, #e8ecff 100%);
  color: #667eea;
  border: 1px dashed #c7d2fe;
  border-radius: 8px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.btn-add-region:hover,
.btn-add-need:hover {
  background: linear-gradient(135deg, #e0e7ff 0%, #d8e0ff 100%);
  border-color: #a5b4fc;
}

.btn-add-region svg,
.btn-add-need svg {
  width: 14px;
  height: 14px;
}

.needs-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 8px;
}

.need-item {
  display: flex;
  gap: 8px;
}

.need-item .form-input {
  flex: 1;
}

.btn-remove-small {
  width: 32px;
  background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
  color: #dc2626;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 16px;
  font-weight: 700;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.btn-remove-small:hover {
  background: linear-gradient(135deg, #fecaca 0%, #fca5a5 100%);
  transform: scale(1.05);
}

.btn-primary {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  padding: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 700;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 3px 10px rgba(102, 126, 234, 0.3);
  letter-spacing: 0.02em;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
}

.btn-primary:active:not(:disabled) {
  transform: translateY(-1px);
}

.btn-primary:disabled {
  opacity: 0.65;
  cursor: not-allowed;
  transform: none;
}

.btn-secondary {
  padding: 12px 24px;
  background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%);
  color: #4a5568;
  border: 2px solid #e2e8f0;
  border-radius: 10px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.btn-secondary:hover {
  border-color: #cbd5e1;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.btn-secondary-small {
  padding: 8px 16px;
  background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%);
  color: #4a5568;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.btn-secondary-small:hover {
  border-color: #cbd5e1;
  transform: translateY(-1px);
}

.btn-action {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 4px 14px rgba(17, 153, 142, 0.35);
}

.btn-action:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(17, 153, 142, 0.45);
}

.btn-action-small {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 3px 10px rgba(17, 153, 142, 0.3);
}

.btn-action-small:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 14px rgba(17, 153, 142, 0.4);
}

.btn-action svg {
  width: 18px;
  height: 18px;
}

.btn-loading {
  display: flex;
  align-items: center;
  gap: 8px;
}

.spinner {
  width: 18px;
  height: 18px;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.content-area {
  background: white;
  padding: 24px 32px;
  min-height: calc(100vh - 88px);
  border-left: none;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 40px;
  text-align: center;
  background: linear-gradient(135deg, #fafbfc 0%, #f1f5f9 100%);
  border-radius: 16px;
  min-height: 500px;
}

.empty-illustration {
  width: 180px;
  height: 180px;
  margin-bottom: 32px;
  color: #667eea;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-10px); }
}

.empty-illustration svg {
  width: 100%;
  height: 100%;
}

.empty-state h3 {
  font-size: 24px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 12px;
}

.empty-state p {
  font-size: 15px;
  color: #64748b;
  margin: 0 0 40px;
  max-width: 400px;
}

.process-steps {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
}

.step {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 20px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.step-num {
  width: 32px;
  height: 32px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.step-text {
  font-size: 14px;
  font-weight: 500;
  color: #475569;
}

.step-arrow {
  width: 20px;
  height: 20px;
  color: #cbd5e1;
  flex-shrink: 0;
}

.output-section {
  margin-bottom: 28px;
}

.output-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 18px;
  padding-bottom: 16px;
  border-bottom: 2px solid #f1f5f9;
}

.output-header h2 {
  font-size: 22px;
  font-weight: 700;
  color: #1e293b;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.output-header h2::before {
  content: '';
  width: 4px;
  height: 22px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 2px;
}

.output-actions {
  display: flex;
  gap: 10px;
}

.output-container {
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  border-radius: 16px;
  padding: 28px;
  max-height: 550px;
  overflow-y: auto;
  box-shadow: inset 0 2px 10px rgba(0, 0, 0, 0.2);
}

.output-log {
  color: #e2e8f0;
  font-family: 'SF Mono', 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  line-height: 1.9;
  white-space: pre-wrap;
  word-wrap: break-word;
  margin: 0;
}

.result-section {
  padding: 0;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 18px;
  border-bottom: 2px solid #f1f5f9;
}

.result-header h2 {
  font-size: 22px;
  font-weight: 700;
  color: #1e293b;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.result-header h2::before {
  content: '';
  width: 4px;
  height: 22px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 2px;
}

.result-actions {
  display: flex;
  gap: 12px;
}

.budget-summary {
  display: flex;
  gap: 24px;
  padding: 24px 28px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 16px;
  margin-bottom: 24px;
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.25);
}

.budget-item {
  display: flex;
  flex-direction: column;
}

.budget-label {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.75);
  margin-bottom: 6px;
  font-weight: 500;
}

.budget-value {
  font-size: 28px;
  font-weight: 800;
  color: white;
  letter-spacing: -0.02em;
}

.design-table-section {
  margin-bottom: 28px;
  padding: 28px;
  background: #fafbfc;
  border-radius: 16px;
  border: 1px solid #e2e8f0;
}

.design-table-section h3 {
  font-size: 22px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 10px 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.design-table-section h3::before {
  content: '';
  width: 4px;
  height: 22px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 2px;
}

.design-table-section .section-desc {
  font-size: 14px;
  color: #64748b;
  margin: 0 0 24px 0;
}

.table-image-container {
  width: 100%;
  max-width: 400px;
  margin: 0 auto 24px;
  position: relative;
  cursor: pointer;
  border-radius: 12px;
  overflow: hidden;
  background: white;
  padding: 12px;
  border: 2px solid #e2e8f0;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.table-image-container:hover {
  border-color: #667eea;
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.2);
  transform: translateY(-2px);
}

.table-thumbnail {
  width: 100%;
  height: auto;
  max-height: 300px;
  object-fit: cover;
  border-radius: 8px;
  display: block;
  filter: blur(0.5px);
  transition: filter 0.3s ease;
}

.table-image-container:hover .table-thumbnail {
  filter: blur(0);
}

.image-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(102, 126, 234, 0.85);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  opacity: 0;
  transition: opacity 0.3s ease;
  border-radius: 10px;
}

.table-image-container:hover .image-overlay {
  opacity: 1;
}

.image-overlay svg {
  width: 48px;
  height: 48px;
  color: white;
}

.image-overlay span {
  color: white;
  font-size: 16px;
  font-weight: 600;
}

.image-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
  padding: 40px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.modal-content {
  position: relative;
  max-width: 95vw;
  max-height: 90vh;
  background: white;
  border-radius: 16px;
  padding: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
  animation: zoomIn 0.3s ease;
}

@keyframes zoomIn {
  from { transform: scale(0.9); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}

.modal-close {
  position: absolute;
  top: -16px;
  right: -16px;
  width: 40px;
  height: 40px;
  background: white;
  border: none;
  border-radius: 50%;
  font-size: 28px;
  color: #1e293b;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
  z-index: 10;
}

.modal-close:hover {
  background: #667eea;
  color: white;
  transform: rotate(90deg);
}

.modal-image {
  max-width: 100%;
  max-height: 85vh;
  border-radius: 8px;
  display: block;
}

.btn-download-table {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 14px 28px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  text-decoration: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 4px 14px rgba(102, 126, 234, 0.3);
}

.btn-download-table:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
}

.design-tabs {
  display: flex;
  gap: 10px;
  margin-bottom: 24px;
  border-bottom: 2px solid #f1f5f9;
  padding-bottom: 14px;
}

.tab-btn {
  padding: 10px 20px;
  background: transparent;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  color: #64748b;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.tab-btn:hover {
  background: linear-gradient(135deg, #f0f4ff 0%, #e8ecff 100%);
  color: #667eea;
}

.tab-btn.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.final-design {
  display: grid;
  gap: 20px;
}

.region-card {
  background: #fafbfc;
  border-radius: 16px;
  padding: 24px;
  border: 1px solid #e2e8f0;
  transition: all 0.3s ease;
}

.region-card:hover {
  border-color: #cbd5e1;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
}

.region-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 18px;
  padding-bottom: 14px;
  border-bottom: 2px solid #e2e8f0;
}

.region-card-header h3 {
  font-size: 18px;
  font-weight: 700;
  color: #1e293b;
  margin: 0;
}

.region-budget {
  font-size: 20px;
  font-weight: 800;
  color: #667eea;
  letter-spacing: -0.02em;
}

.region-params {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  margin-bottom: 18px;
}

.param-row {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.param-label {
  font-size: 12px;
  color: #64748b;
  font-weight: 600;
}

.param-value {
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
}

.param-value.small {
  font-size: 12px;
  font-weight: 500;
}

.fixture-recommendation {
  background: white;
  border-radius: 12px;
  padding: 18px;
  margin-bottom: 18px;
  border: 1px solid #e2e8f0;
}

.fixture-recommendation h4 {
  font-size: 14px;
  font-weight: 700;
  color: #475569;
  margin: 0 0 14px;
}

.fixture-detail {
  padding: 14px;
  background: #fafbfc;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
}

.fixture-model {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 10px;
}

.fixture-params-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  font-size: 13px;
  color: #64748b;
  font-weight: 500;
}

.design-concept h4 {
  font-size: 14px;
  font-weight: 700;
  color: #475569;
  margin: 0 0 10px;
}

.design-concept p {
  font-size: 14px;
  color: #64748b;
  line-height: 1.7;
  margin: 0;
}

.preliminary-design pre {
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  color: #a0aec0;
  padding: 24px;
  border-radius: 16px;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.7;
  font-family: 'SF Mono', 'Consolas', 'Monaco', monospace;
}

.table-container {
  overflow-x: auto;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
}

.design-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.design-table th,
.design-table td {
  padding: 14px 16px;
  text-align: left;
  border-bottom: 1px solid #e2e8f0;
}

.design-table th {
  font-weight: 700;
  color: #475569;
  background: linear-gradient(135deg, #fafbfc 0%, #f1f5f9 100%);
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.design-table td {
  color: #1e293b;
}

.total-row {
  background: linear-gradient(135deg, #f0f4ff 0%, #e8ecff 100%);
}

.total-row td {
  font-weight: 700;
}

.image-generation-section {
  margin-top: 40px;
  padding-top: 32px;
  border-top: 2px solid #f1f5f9;
}

.image-generation-section h3 {
  font-size: 20px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 10px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.image-generation-section h3::before {
  content: '';
  width: 4px;
  height: 20px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  border-radius: 2px;
}

.section-desc {
  font-size: 14px;
  color: #64748b;
  margin: 0 0 24px;
  font-weight: 500;
}

.image-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 18px;
}

.btn-generate {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 14px 28px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 700;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 4px 14px rgba(240, 147, 251, 0.35);
  letter-spacing: 0.02em;
}

.btn-generate:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(240, 147, 251, 0.45);
}

.btn-generate:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.generated-image {
  margin-top: 28px;
}

.generated-image h4 {
  font-size: 15px;
  font-weight: 700;
  color: #475569;
  margin: 0 0 14px;
}

.generated-image img {
  width: 100%;
  max-width: 600px;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
}

.next-step-section {
  margin-top: 32px;
  padding: 28px;
  background: #f0f9ff;
  border-radius: 16px;
  border: 2px solid #bae6fd;
}

.next-step-section h3 {
  font-size: 20px;
  font-weight: 700;
  color: #0369a1;
  margin: 0 0 10px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.next-step-section h3::before {
  content: '';
  width: 4px;
  height: 20px;
  background: #0ea5e9;
  border-radius: 2px;
}

.next-step-section .section-desc {
  font-size: 14px;
  color: #0284c7;
  margin: 0 0 24px;
  font-weight: 500;
}

.action-buttons-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.btn-action {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 22px;
  background: white;
  border: 2px solid transparent;
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  text-align: left;
}

.btn-action:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.12);
}

.btn-primary-action {
  border-color: #3b82f6;
}

.btn-primary-action:hover {
  background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%);
}

.btn-secondary-action {
  border-color: #8b5cf6;
}

.btn-secondary-action:hover {
  background: linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%);
}

.action-icon {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  color: #3b82f6;
}

.btn-secondary-action .action-icon {
  color: #8b5cf6;
}

.btn-table-action {
  border-color: #10b981;
}

.btn-table-action:hover {
  background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
}

.btn-table-action .action-icon {
  color: #10b981;
}

.action-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.action-title {
  font-size: 17px;
  font-weight: 700;
  color: #1e293b;
}

.action-desc {
  font-size: 13px;
  color: #64748b;
  font-weight: 500;
}

.action-arrow {
  width: 26px;
  height: 26px;
  color: #94a3b8;
  flex-shrink: 0;
}

@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: minmax(320px, 380px) minmax(500px, 1fr);
    padding: 0;
  }
  
  .action-buttons-grid {
    grid-template-columns: 1fr;
  }
  
  .page-header {
    padding: 16px 20px;
    flex-wrap: wrap;
    gap: 16px;
  }
  
  .header-templates {
    width: 100%;
    justify-content: flex-end;
  }
  
  .sidebar {
    height: calc(100vh - 130px);
  }
  
  .content-area {
    padding: 20px;
  }
}

@media (max-width: 992px) {
  .main-content {
    grid-template-columns: 1fr;
    padding: 24px;
  }
  
  .sidebar {
    position: static;
    height: auto;
    max-height: none;
    overflow-y: visible;
    padding: 0;
    border-right: none;
    border-bottom: 1px solid #e2e8f0;
  }
  
  .content-area {
    border-left: none;
    padding: 24px 0;
    min-height: auto;
  }
  
  .process-steps {
    gap: 12px;
  }
  
  .step {
    padding: 10px 16px;
  }
}

@media (max-width: 768px) {
  .design-proposal-view {
    padding: 0;
  }
  
  .page-header {
    padding: 16px 20px;
  }
  
  .header-text h1 {
    font-size: 20px;
  }
  
  .header-templates {
    gap: 8px;
  }
  
  .template-btn-header {
    padding: 8px 14px;
    font-size: 13px;
  }
  
  .main-content {
    padding: 20px;
  }
  
  .card {
    padding: 20px;
  }
  
  .content-area {
    padding: 20px 0;
    min-height: auto;
  }
  
  .empty-state {
    padding: 40px 20px;
    min-height: 400px;
  }
  
  .empty-illustration {
    width: 140px;
    height: 140px;
  }
  
  .budget-summary {
    padding: 20px;
  }
  
  .budget-value {
    font-size: 24px;
  }
}
</style>
