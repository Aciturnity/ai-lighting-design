<template>
  <div class="luminaire-page">
    <div class="page-header">
      <h1 class="page-title">灯具库</h1>
      <p class="page-subtitle">共 {{ totalCount }} 款灯具产品</p>
    </div>

    <div class="search-section">
      <div class="search-bar">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索灯具型号、编号、品牌..."
          size="large"
          clearable
          @input="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>

      <div class="filter-section">
        <div class="filter-item">
          <span class="filter-label">品牌筛选：</span>
          <el-select
            v-model="selectedBrand"
            placeholder="全部品牌"
            clearable
            size="large"
            @change="handleBrandChange"
          >
            <el-option
              v-for="brand in brandOptions"
              :key="brand.value"
              :label="`${brand.label} (${brand.count})`"
              :value="brand.value"
            />
          </el-select>
        </div>

        <div class="filter-item">
          <span class="filter-label">每页显示：</span>
          <el-select v-model="pageSize" size="large" @change="handlePageSizeChange">
            <el-option :value="12" label="12 条" />
            <el-option :value="24" label="24 条" />
            <el-option :value="48" label="48 条" />
            <el-option :value="96" label="96 条" />
          </el-select>
        </div>
      </div>

      <div class="structured-filter">
        <div class="structured-filter-header" @click="toggleStructuredFilter">
          <span class="header-title">
            <el-icon><Setting /></el-icon>
            结构化检索
          </span>
          <el-icon :class="{ 'is-active': showStructuredFilter }"><ArrowDown /></el-icon>
        </div>
        
        <el-collapse-transition>
          <div v-show="showStructuredFilter" class="structured-filter-content">
            <div class="filter-row">
              <div class="filter-group">
                <label class="filter-group-label">额定功率 (W)</label>
                <div class="range-input">
                  <el-input-number
                    v-model="structuredParams.minPower"
                    :min="0"
                    :max="500"
                    :precision="1"
                    placeholder="最小"
                    controls-position="right"
                    size="default"
                  />
                  <span class="range-separator">-</span>
                  <el-input-number
                    v-model="structuredParams.maxPower"
                    :min="0"
                    :max="500"
                    :precision="1"
                    placeholder="最大"
                    controls-position="right"
                    size="default"
                  />
                </div>
              </div>

              <div class="filter-group">
                <label class="filter-group-label">总光通量 (lm)</label>
                <div class="range-input">
                  <el-input-number
                    v-model="structuredParams.minFlux"
                    :min="0"
                    :max="50000"
                    placeholder="最小"
                    controls-position="right"
                    size="default"
                  />
                  <span class="range-separator">-</span>
                  <el-input-number
                    v-model="structuredParams.maxFlux"
                    :min="0"
                    :max="50000"
                    placeholder="最大"
                    controls-position="right"
                    size="default"
                  />
                </div>
              </div>
            </div>

            <div class="filter-row">
              <div class="filter-group">
                <label class="filter-group-label">色温 (K)</label>
                <div class="range-input">
                  <el-input-number
                    v-model="structuredParams.minCct"
                    :min="2000"
                    :max="10000"
                    placeholder="最小"
                    controls-position="right"
                    size="default"
                  />
                  <span class="range-separator">-</span>
                  <el-input-number
                    v-model="structuredParams.maxCct"
                    :min="2000"
                    :max="10000"
                    placeholder="最大"
                    controls-position="right"
                    size="default"
                  />
                </div>
              </div>

              <div class="filter-group">
                <label class="filter-group-label">显色指数 (Ra)</label>
                <div class="range-input">
                  <el-input-number
                    v-model="structuredParams.minCri"
                    :min="0"
                    :max="100"
                    placeholder="最小"
                    controls-position="right"
                    size="default"
                  />
                  <span class="range-separator">-</span>
                  <el-input-number
                    v-model="structuredParams.maxCri"
                    :min="0"
                    :max="100"
                    placeholder="最大"
                    controls-position="right"
                    size="default"
                  />
                </div>
              </div>
            </div>

            <div class="filter-row">
              <div class="filter-group">
                <label class="filter-group-label">光源种类</label>
                <el-select
                  v-model="structuredParams.lightSource"
                  placeholder="全部"
                  clearable
                  size="default"
                  style="width: 200px"
                >
                  <el-option label="LED" value="LED" />
                </el-select>
              </div>

              <div class="filter-group">
                <label class="filter-group-label">安装方式</label>
                <el-select
                  v-model="structuredParams.installationMethod"
                  placeholder="全部"
                  clearable
                  size="default"
                  style="width: 200px"
                >
                  <el-option label="嵌入式安装" value="嵌入式安装" />
                  <el-option label="吸顶式安装" value="吸顶式安装" />
                  <el-option label="悬挂式安装" value="悬挂式安装" />
                  <el-option label="轨道式安装" value="轨道式安装" />
                  <el-option label="壁挂式安装" value="壁挂式安装" />
                </el-select>
              </div>
            </div>

            <div class="filter-actions">
              <el-button @click="resetStructuredParams" size="default">
                <el-icon><RefreshRight /></el-icon>
                重置条件
              </el-button>
              <el-button type="primary" @click="applyStructuredFilter" size="default">
                <el-icon><Search /></el-icon>
                应用筛选
              </el-button>
            </div>

            <div v-if="activeFilterCount > 0" class="active-filters">
              <span class="active-filters-label">当前筛选条件：</span>
              <el-tag
                v-if="structuredParams.minPower || structuredParams.maxPower"
                closable
                @close="clearFilter('power')"
              >
                功率: {{ structuredParams.minPower || 0 }}-{{ structuredParams.maxPower || '∞' }}W
              </el-tag>
              <el-tag
                v-if="structuredParams.minFlux || structuredParams.maxFlux"
                closable
                @close="clearFilter('flux')"
              >
                光通量: {{ structuredParams.minFlux || 0 }}-{{ structuredParams.maxFlux || '∞' }}lm
              </el-tag>
              <el-tag
                v-if="structuredParams.minCct || structuredParams.maxCct"
                closable
                @close="clearFilter('cct')"
              >
                色温: {{ structuredParams.minCct || 2000 }}-{{ structuredParams.maxCct || 10000 }}K
              </el-tag>
              <el-tag
                v-if="structuredParams.minCri || structuredParams.maxCri"
                closable
                @close="clearFilter('cri')"
              >
                显指: Ra{{ structuredParams.minCri || 0 }}-{{ structuredParams.maxCri || 100 }}
              </el-tag>
              <el-tag
                v-if="structuredParams.lightSource"
                closable
                @close="clearFilter('lightSource')"
              >
                光源: {{ structuredParams.lightSource }}
              </el-tag>
              <el-tag
                v-if="structuredParams.installationMethod"
                closable
                @close="clearFilter('installation')"
              >
                安装: {{ structuredParams.installationMethod }}
              </el-tag>
            </div>
          </div>
        </el-collapse-transition>
      </div>
    </div>

    <div v-loading="loading" class="product-section">
      <div v-if="filteredProducts.length === 0 && !loading" class="empty-state">
        <el-empty description="未找到匹配的灯具产品" />
      </div>

      <div v-else class="product-grid">
        <div
          v-for="product in paginatedProducts"
          :key="product.产品ID"
          class="product-card"
          @click="showProductDetail(product)"
        >
          <div class="product-image">
            <img
              :src="getProductImageUrl(product)"
              :alt="product.产品型号"
              @error="handleImageError"
            />
            <div v-if="!product.产品型号" class="no-image-placeholder">
              <el-icon :size="48"><Picture /></el-icon>
            </div>
          </div>
          <div class="product-info">
            <div class="product-brand">{{ product.品牌 }}</div>
            <div class="product-model" :title="product.产品型号">
              {{ product.产品型号 || '型号未知' }}
            </div>
            <div class="product-params" v-if="product.结构化参数">
              <span v-if="product.结构化参数.功率_W">{{ product.结构化参数.功率_W }}W</span>
              <span v-if="product.结构化参数.色温_K">{{ product.结构化参数.色温_K }}K</span>
              <span v-if="product.结构化参数.显色指数_Ra">Ra{{ product.结构化参数.显色指数_Ra }}</span>
              <span v-if="product.结构化参数.光通量_lm">{{ product.结构化参数.光通量_lm }}lm</span>
            </div>
            <div class="product-code">{{ product.产品编号 || '-' }}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="pagination-section">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="filteredProducts.length"
        layout="total, prev, pager, next, jumper"
        @current-change="handlePageChange"
      />
    </div>

    <el-dialog
      v-model="detailVisible"
      :title="selectedProduct?.产品型号 || '灯具详情'"
      width="700px"
      class="product-detail-dialog"
    >
      <div v-if="selectedProduct" class="product-detail">
        <div class="detail-images">
          <div class="main-image">
            <img
              :src="getProductImageUrl(selectedProduct)"
              :alt="selectedProduct.产品型号"
              @error="handleImageError"
            />
          </div>
          <div class="sub-images">
            <div class="sub-image-item">
              <img
                :src="getCurveImageUrl(selectedProduct)"
                alt="配光曲线图"
                @error="handleImageError"
              />
              <span>配光曲线图</span>
            </div>
          </div>
        </div>
        <div class="detail-info">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="产品型号">
              {{ selectedProduct.产品型号 || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="产品编号">
              {{ selectedProduct.产品编号 || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="品牌">
              {{ selectedProduct.品牌 || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="产品ID">
              {{ selectedProduct.产品ID }}
            </el-descriptions-item>
            <el-descriptions-item label="文件夹名称">
              {{ selectedProduct.文件夹名称 || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="结构化参数" v-if="selectedProduct.结构化参数">
              <div class="parsed-params">
                <span v-if="selectedProduct.结构化参数.功率_W">功率: {{ selectedProduct.结构化参数.功率_W }}W</span>
                <span v-if="selectedProduct.结构化参数.色温_K">色温: {{ selectedProduct.结构化参数.色温_K }}K</span>
                <span v-if="selectedProduct.结构化参数.显色指数_Ra">显指: Ra{{ selectedProduct.结构化参数.显色指数_Ra }}</span>
                <span v-if="selectedProduct.结构化参数.光通量_lm">光通量: {{ selectedProduct.结构化参数.光通量_lm }}lm</span>
                <span v-if="selectedProduct.结构化参数.光效_lmW">光效: {{ selectedProduct.结构化参数.光效_lmW }}lm/W</span>
                <span v-if="selectedProduct.结构化参数.防护等级_IP">防护等级: {{ selectedProduct.结构化参数.防护等级_IP }}</span>
                <span v-if="selectedProduct.结构化参数.光源种类">光源: {{ selectedProduct.结构化参数.光源种类 }}</span>
                <span v-if="selectedProduct.结构化参数.安装方式">安装: {{ selectedProduct.结构化参数.安装方式 }}</span>
              </div>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Search, Picture, Setting, ArrowDown, RefreshRight } from '@element-plus/icons-vue'
import type { LuminaireProduct, LuminaireData, BrandOption } from '@/types/luminaire'

interface StructuredParams {
  minPower: number | undefined
  maxPower: number | undefined
  minFlux: number | undefined
  maxFlux: number | undefined
  minCct: number | undefined
  maxCct: number | undefined
  minCri: number | undefined
  maxCri: number | undefined
  lightSource: string
  installationMethod: string
}

interface ParsedParams {
  功率_W: string | null
  光通量_lm: string | null
  色温_K: string | null
  显色指数_Ra: string | null
  光效_lmW: string | null
  防护等级_IP: string | null
  光源种类: string | null
  安装方式: string | null
}

interface ProductWithParams extends LuminaireProduct {
  结构化参数?: ParsedParams
}

const loading = ref(false)
const products = ref<ProductWithParams[]>([])
const searchKeyword = ref('')
const selectedBrand = ref('')
const currentPage = ref(1)
const pageSize = ref(24)
const detailVisible = ref(false)
const selectedProduct = ref<ProductWithParams | null>(null)
const showStructuredFilter = ref(false)

const structuredParams = ref<StructuredParams>({
  minPower: undefined,
  maxPower: undefined,
  minFlux: undefined,
  maxFlux: undefined,
  minCct: undefined,
  maxCct: undefined,
  minCri: undefined,
  maxCri: undefined,
  lightSource: '',
  installationMethod: ''
})

const totalCount = computed(() => products.value.length)

const brandOptions = computed<BrandOption[]>(() => {
  const brandMap = new Map<string, number>()
  products.value.forEach((p) => {
    const brand = p.品牌
    if (brand && brand.trim()) {
      brandMap.set(brand, (brandMap.get(brand) || 0) + 1)
    }
  })
  return Array.from(brandMap.entries())
    .map(([label, count]) => ({ label, value: label, count }))
    .sort((a, b) => b.count - a.count)
})

const activeFilterCount = computed(() => {
  let count = 0
  if (structuredParams.value.minPower || structuredParams.value.maxPower) count++
  if (structuredParams.value.minFlux || structuredParams.value.maxFlux) count++
  if (structuredParams.value.minCct || structuredParams.value.maxCct) count++
  if (structuredParams.value.minCri || structuredParams.value.maxCri) count++
  if (structuredParams.value.lightSource) count++
  if (structuredParams.value.installationMethod) count++
  return count
})

const matchStructuredParams = (params: ParsedParams | undefined): boolean => {
  if (!params) return false
  
  const sp = structuredParams.value

  if (sp.minPower !== undefined && params.功率_W) {
    const power = parseFloat(params.功率_W)
    if (!isNaN(power) && power < sp.minPower) return false
  }
  if (sp.maxPower !== undefined && params.功率_W) {
    const power = parseFloat(params.功率_W)
    if (!isNaN(power) && power > sp.maxPower) return false
  }

  if (sp.minFlux !== undefined && params.光通量_lm) {
    const flux = parseFloat(params.光通量_lm)
    if (!isNaN(flux) && flux < sp.minFlux) return false
  }
  if (sp.maxFlux !== undefined && params.光通量_lm) {
    const flux = parseFloat(params.光通量_lm)
    if (!isNaN(flux) && flux > sp.maxFlux) return false
  }

  if (sp.minCct !== undefined && params.色温_K) {
    const cct = parseFloat(params.色温_K)
    if (!isNaN(cct) && cct < sp.minCct) return false
  }
  if (sp.maxCct !== undefined && params.色温_K) {
    const cct = parseFloat(params.色温_K)
    if (!isNaN(cct) && cct > sp.maxCct) return false
  }

  if (sp.minCri !== undefined && params.显色指数_Ra) {
    const cri = parseFloat(params.显色指数_Ra)
    if (!isNaN(cri) && cri < sp.minCri) return false
  }
  if (sp.maxCri !== undefined && params.显色指数_Ra) {
    const cri = parseFloat(params.显色指数_Ra)
    if (!isNaN(cri) && cri > sp.maxCri) return false
  }

  if (sp.lightSource && params.光源种类) {
    if (!params.光源种类.includes(sp.lightSource)) {
      return false
    }
  }

  if (sp.installationMethod && params.安装方式) {
    if (!params.安装方式.includes(sp.installationMethod)) {
      return false
    }
  }

  return true
}

const filteredProducts = computed(() => {
  let result = products.value

  if (searchKeyword.value) {
    const keyword = searchKeyword.value.toLowerCase()
    result = result.filter(
      (p) =>
        p.产品型号?.toLowerCase().includes(keyword) ||
        p.产品编号?.toLowerCase().includes(keyword) ||
        p.品牌?.toLowerCase().includes(keyword)
    )
  }

  if (selectedBrand.value) {
    result = result.filter((p) => p.品牌 === selectedBrand.value)
  }

  if (activeFilterCount.value > 0) {
    result = result.filter((p) => {
      return matchStructuredParams(p.结构化参数)
    })
  }

  return result
})

const paginatedProducts = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredProducts.value.slice(start, end)
})

const getProductImageUrl = (product: LuminaireProduct): string => {
  const folderName = product.文件夹名称
  if (!folderName) return ''
  const actualFolderName = `-${folderName}`
  return `/luminaire-images/${actualFolderName}/${actualFolderName}灯具图片.jpg`
}

const getCurveImageUrl = (product: LuminaireProduct): string => {
  const folderName = product.文件夹名称
  if (!folderName) return ''
  const actualFolderName = `-${folderName}`
  return `/luminaire-images/${actualFolderName}/${actualFolderName}配光曲线图.jpg`
}

const handleImageError = (e: Event) => {
  const target = e.target as HTMLImageElement
  target.style.display = 'none'
}

const handleSearch = () => {
  currentPage.value = 1
}

const handleBrandChange = () => {
  currentPage.value = 1
}

const handlePageSizeChange = () => {
  currentPage.value = 1
}

const handlePageChange = () => {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const showProductDetail = (product: ProductWithParams) => {
  selectedProduct.value = product
  detailVisible.value = true
}

const toggleStructuredFilter = () => {
  showStructuredFilter.value = !showStructuredFilter.value
}

const resetStructuredParams = () => {
  structuredParams.value = {
    minPower: undefined,
    maxPower: undefined,
    minFlux: undefined,
    maxFlux: undefined,
    minCct: undefined,
    maxCct: undefined,
    minCri: undefined,
    maxCri: undefined,
    lightSource: '',
    installationMethod: ''
  }
  currentPage.value = 1
}

const applyStructuredFilter = () => {
  currentPage.value = 1
}

const clearFilter = (type: string) => {
  switch (type) {
    case 'power':
      structuredParams.value.minPower = undefined
      structuredParams.value.maxPower = undefined
      break
    case 'flux':
      structuredParams.value.minFlux = undefined
      structuredParams.value.maxFlux = undefined
      break
    case 'cct':
      structuredParams.value.minCct = undefined
      structuredParams.value.maxCct = undefined
      break
    case 'cri':
      structuredParams.value.minCri = undefined
      structuredParams.value.maxCri = undefined
      break
    case 'lightSource':
      structuredParams.value.lightSource = ''
      break
    case 'installation':
      structuredParams.value.installationMethod = ''
      break
  }
  currentPage.value = 1
}

const loadProducts = async () => {
  loading.value = true
  try {
    const response = await fetch('/data/products_summary.json')
    const data: LuminaireData = await response.json()
    products.value = data.产品列表
      .filter((p) => p.产品型号 && p.品牌 && p.品牌.trim())
  } catch (error) {
    console.error('Failed to load products:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadProducts()
})
</script>

<style scoped>
.luminaire-page {
  padding: 24px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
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

.search-section {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.search-bar {
  margin-bottom: 16px;
}

.search-bar :deep(.el-input__wrapper) {
  border-radius: 8px;
}

.filter-section {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.filter-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  color: #666;
  font-size: 14px;
  white-space: nowrap;
}

.structured-filter {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
}

.structured-filter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f5f7fa;
  cursor: pointer;
  transition: background 0.3s;
}

.structured-filter-header:hover {
  background: #ecf0f5;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.structured-filter-header .el-icon {
  transition: transform 0.3s;
}

.structured-filter-header .el-icon.is-active {
  transform: rotate(180deg);
}

.structured-filter-content {
  padding: 20px;
}

.filter-row {
  display: flex;
  gap: 24px;
  margin-bottom: 16px;
}

.filter-row:last-of-type {
  margin-bottom: 20px;
}

.filter-group {
  flex: 1;
}

.filter-group-label {
  display: block;
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
  font-weight: 500;
}

.range-input {
  display: flex;
  align-items: center;
  gap: 8px;
}

.range-input :deep(.el-input-number) {
  flex: 1;
}

.range-separator {
  color: #909399;
  font-size: 14px;
}

.filter-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.active-filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
  margin-top: 16px;
}

.active-filters-label {
  font-size: 13px;
  color: #909399;
}

.active-filters :deep(.el-tag) {
  margin: 0;
}

.product-section {
  min-height: 400px;
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 20px;
}

.product-card {
  background: white;
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s ease;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.product-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.product-image {
  width: 100%;
  height: 180px;
  background: #f8f9fa;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.product-image img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.no-image-placeholder {
  color: #ccc;
}

.product-info {
  padding: 16px;
}

.product-brand {
  font-size: 12px;
  color: #409eff;
  font-weight: 500;
  margin-bottom: 6px;
}

.product-model {
  font-size: 14px;
  font-weight: 600;
  color: #1a1a2e;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-params {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 4px;
}

.product-params span {
  font-size: 12px;
  color: #909399;
  background: #f4f4f5;
  padding: 2px 6px;
  border-radius: 4px;
}

.product-code {
  font-size: 12px;
  color: #999;
}

.empty-state {
  padding: 60px 0;
}

.pagination-section {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}

.product-detail-dialog :deep(.el-dialog__body) {
  padding: 20px;
}

.product-detail {
  display: flex;
  gap: 24px;
}

.detail-images {
  flex: 0 0 280px;
}

.main-image {
  width: 100%;
  height: 200px;
  background: #f8f9fa;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  margin-bottom: 12px;
}

.main-image img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.sub-images {
  display: flex;
  gap: 12px;
}

.sub-image-item {
  flex: 1;
  text-align: center;
}

.sub-image-item img {
  width: 100%;
  height: 80px;
  object-fit: contain;
  background: #f8f9fa;
  border-radius: 6px;
}

.sub-image-item span {
  display: block;
  font-size: 12px;
  color: #666;
  margin-top: 4px;
}

.detail-info {
  flex: 1;
}

.parsed-params {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.parsed-params span {
  font-size: 13px;
  color: #606266;
  background: #f4f4f5;
  padding: 4px 10px;
  border-radius: 4px;
}
</style>
