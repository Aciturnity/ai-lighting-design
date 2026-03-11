<template>
  <div class="audit-page">
    <div class="page-header">
      <h1 class="page-title">灯具方案审核</h1>
      <p class="page-subtitle">审核灯光设计方案，管理审核流程</p>
    </div>

    <div class="filter-bar">
      <el-select v-model="filterStatus" placeholder="审核状态" clearable style="width: 150px" @change="loadSchemes">
        <el-option label="全部状态" value="" />
        <el-option label="待审核" value="pending" />
        <el-option label="已通过" value="approved" />
        <el-option label="已拒绝" value="rejected" />
      </el-select>
      
      <el-input
        v-model="searchKeyword"
        placeholder="搜索方案名称..."
        style="width: 250px; margin-left: 12px"
        clearable
        @input="loadSchemes"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
    </div>

    <el-table :data="schemes" stripe style="width: 100%" v-loading="loading">
      <el-table-column prop="id" label="方案ID" width="100" />
      <el-table-column prop="name" label="方案名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="customer" label="客户名称" width="120" />
      <el-table-column prop="space_type" label="空间类型" width="100" />
      <el-table-column prop="budget" label="预算" width="120">
        <template #default="{ row }">
          ¥{{ row.budget }}
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="提交时间" width="160">
        <template #default="{ row }">
          {{ formatDate(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)" size="small">
            {{ getStatusName(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" size="small" @click="viewScheme(row)">查看</el-button>
          <el-button type="success" size="small" @click="approveScheme(row)" :disabled="row.status !== 'pending'">通过</el-button>
          <el-button type="danger" size="small" @click="rejectScheme(row)" :disabled="row.status !== 'pending'">拒绝</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-section">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="totalSchemes"
        layout="total, prev, pager, next"
        @current-change="loadSchemes"
      />
    </div>

    <el-dialog v-model="detailVisible" title="方案详情" width="900px" class="scheme-detail-dialog">
      <div v-if="selectedScheme" class="scheme-detail">
        <div class="detail-header">
          <div class="detail-title">
            <h3>{{ selectedScheme.name }}</h3>
            <el-tag :type="getStatusType(selectedScheme.status)" size="large">
              {{ getStatusName(selectedScheme.status) }}
            </el-tag>
          </div>
          <div class="detail-meta">
            <span><strong>客户：</strong>{{ selectedScheme.customer }}</span>
            <span><strong>提交时间：</strong>{{ formatDate(selectedScheme.created_at) }}</span>
          </div>
        </div>
        
        <el-descriptions :column="4" border class="detail-descriptions">
          <el-descriptions-item label="空间类型">{{ getSpaceTypeName(selectedScheme.space_type) }}</el-descriptions-item>
          <el-descriptions-item label="空间面积">{{ selectedScheme.area }}㎡</el-descriptions-item>
          <el-descriptions-item label="设计风格">{{ selectedScheme.style || '-' }}</el-descriptions-item>
          <el-descriptions-item label="项目预算">
            <span class="budget-value">¥{{ selectedScheme.budget?.toLocaleString() }}</span>
          </el-descriptions-item>
        </el-descriptions>
        
        <div class="detail-section" v-if="selectedScheme.products && selectedScheme.products.length > 0">
          <h4>
            <el-icon><List /></el-icon>
            灯具清单
          </h4>
          <div class="products-list">
            <div v-for="(product, index) in selectedScheme.products" :key="index" class="product-card">
              <div class="product-header">
                <span class="product-region">{{ product.region }}</span>
                <span class="product-model">{{ product.model }}</span>
              </div>
              <div class="product-params" v-if="product.params">
                <div class="param-item">
                  <span class="param-label">功率</span>
                  <span class="param-value">{{ product.params['额定光源功率(瓦)'] }}W</span>
                </div>
                <div class="param-item">
                  <span class="param-label">光通量</span>
                  <span class="param-value">{{ product.params['总光通量(流明)'] }}lm</span>
                </div>
                <div class="param-item">
                  <span class="param-label">色温</span>
                  <span class="param-value">{{ product.params['色温(K)'] }}K</span>
                </div>
                <div class="param-item">
                  <span class="param-label">显指</span>
                  <span class="param-value">Ra{{ product.params['显色指数(RA)'] }}</span>
                </div>
                <div class="param-item">
                  <span class="param-label">单价</span>
                  <span class="param-value price">¥{{ product.params['单价(元)'] }}</span>
                </div>
                <div class="param-item">
                  <span class="param-label">数量</span>
                  <span class="param-value">{{ product.quantity }}个</span>
                </div>
              </div>
              <div class="design-concept" v-if="product.design_concept">
                <span class="concept-label">设计理念：</span>
                <span class="concept-text">{{ product.design_concept }}</span>
              </div>
            </div>
          </div>
        </div>
        
        <div v-if="selectedScheme.audit_comment" class="audit-comment-section">
          <h4>审核意见</h4>
          <p>{{ selectedScheme.audit_comment }}</p>
        </div>
        
        <div class="detail-actions">
          <el-button type="primary" @click="goToInteriorDesign">
            <el-icon><Picture /></el-icon>
            生成效果图
          </el-button>
        </div>
        
        <div v-if="selectedScheme.status === 'pending'" class="audit-actions">
          <el-input
            v-model="auditComment"
            type="textarea"
            :rows="3"
            placeholder="请输入审核意见..."
          />
          <div class="action-buttons">
            <el-button type="success" @click="handleApprove">
              <el-icon><Select /></el-icon>
              通过审核
            </el-button>
            <el-button type="danger" @click="handleReject">
              <el-icon><CloseBold /></el-icon>
              拒绝方案
            </el-button>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, List, Select, CloseBold, Picture } from '@element-plus/icons-vue'
import { getAuditSchemes, approveScheme as apiApproveScheme, rejectScheme as apiRejectScheme, type AuditScheme } from '@/api/audit'

const router = useRouter()

const loading = ref(false)
const filterStatus = ref('')
const searchKeyword = ref('')
const currentPage = ref(1)
const pageSize = ref(10)
const totalSchemes = ref(0)
const detailVisible = ref(false)
const selectedScheme = ref<AuditScheme | null>(null)
const auditComment = ref('')

const schemes = ref<AuditScheme[]>([])

const loadSchemes = async () => {
  loading.value = true
  try {
    const res = await getAuditSchemes({
      status: filterStatus.value || undefined,
      keyword: searchKeyword.value || undefined,
      page: currentPage.value,
      page_size: pageSize.value
    })
    schemes.value = res.data.items
    totalSchemes.value = res.data.total
  } catch (error) {
    console.error('加载方案列表失败:', error)
  } finally {
    loading.value = false
  }
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const getStatusName = (status: string) => {
  const map: Record<string, string> = {
    pending: '待审核',
    approved: '已通过',
    rejected: '已拒绝'
  }
  return map[status] || status
}

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger'
  }
  return map[status] || ''
}

const getSpaceTypeName = (spaceType: string) => {
  const map: Record<string, string> = {
    office: '办公空间',
    restaurant: '餐饮空间',
    retail: '零售空间',
    residential: '住宅空间',
    industrial: '工业空间',
    other: '其他'
  }
  return map[spaceType] || spaceType
}

const goToInteriorDesign = () => {
  if (!selectedScheme.value) return
  
  router.push({
    path: '/lighting/design',
    query: {
      scheme_name: selectedScheme.value.name,
      from: 'audit',
      scheme_id: selectedScheme.value.id
    }
  })
  
  detailVisible.value = false
}

const viewScheme = (scheme: AuditScheme) => {
  selectedScheme.value = scheme
  auditComment.value = scheme.audit_comment || ''
  detailVisible.value = true
}

const handleApprove = async () => {
  if (!selectedScheme.value) return
  
  try {
    await ElMessageBox.confirm('确定通过该方案审核？', '确认', { type: 'success' })
    await apiApproveScheme(selectedScheme.value.id, auditComment.value)
    ElMessage.success('方案已通过审核')
    detailVisible.value = false
    loadSchemes()
  } catch {}
}

const handleReject = async () => {
  if (!selectedScheme.value) return
  
  if (!auditComment.value) {
    ElMessage.warning('请输入拒绝原因')
    return
  }
  
  try {
    await ElMessageBox.confirm('确定拒绝该方案？', '确认', { type: 'warning' })
    await apiRejectScheme(selectedScheme.value.id, auditComment.value)
    ElMessage.warning('方案已拒绝')
    detailVisible.value = false
    loadSchemes()
  } catch {}
}

const approveScheme = async (scheme: AuditScheme) => {
  try {
    await ElMessageBox.confirm('确定通过该方案审核？', '确认', { type: 'success' })
    await apiApproveScheme(scheme.id)
    ElMessage.success('方案已通过审核')
    loadSchemes()
  } catch {}
}

const rejectScheme = async (scheme: AuditScheme) => {
  try {
    const { value } = await ElMessageBox.prompt('请输入拒绝原因', '拒绝方案', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputPattern: /.+/,
      inputErrorMessage: '请输入拒绝原因'
    })
    await apiRejectScheme(scheme.id, value)
    ElMessage.warning('方案已拒绝')
    loadSchemes()
  } catch {}
}

onMounted(() => {
  loadSchemes()
})
</script>

<style scoped>
.audit-page {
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

.filter-bar {
  display: flex;
  align-items: center;
  margin-bottom: 24px;
  padding: 16px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.pagination-section {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}

.scheme-detail {
  padding: 0;
}

.detail-header {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #e5e7eb;
}

.detail-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.detail-title h3 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #1a1a2e;
}

.detail-meta {
  display: flex;
  gap: 24px;
  color: #666;
  font-size: 14px;
}

.detail-descriptions {
  margin-bottom: 24px;
}

.budget-value {
  font-size: 16px;
  font-weight: 600;
  color: #667eea;
}

.detail-section {
  margin-top: 24px;
}

.detail-section h4 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
}

.products-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.product-card {
  background: #f8fafc;
  border-radius: 12px;
  padding: 16px;
  border: 1px solid #e2e8f0;
}

.product-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.product-region {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
}

.product-model {
  font-size: 15px;
  font-weight: 600;
  color: #1a1a2e;
}

.product-params {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.param-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.param-label {
  font-size: 12px;
  color: #666;
}

.param-value {
  font-size: 14px;
  font-weight: 500;
  color: #1a1a2e;
}

.param-value.price {
  color: #f59e0b;
}

.design-concept {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed #e2e8f0;
  font-size: 13px;
  color: #666;
  line-height: 1.6;
}

.concept-label {
  font-weight: 500;
  color: #1a1a2e;
}

.audit-comment-section {
  margin-top: 24px;
  padding: 16px;
  background: #fffbeb;
  border-radius: 8px;
  border: 1px solid #fcd34d;
}

.audit-comment-section h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #92400e;
}

.audit-comment-section p {
  margin: 0;
  color: #78350f;
}

.detail-actions {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #e5e7eb;
  display: flex;
  justify-content: center;
}

.audit-actions {
  margin-top: 24px;
  padding-top: 24px;
  border-top: 1px solid #e5e7eb;
}

.action-buttons {
  display: flex;
  gap: 12px;
  margin-top: 12px;
  justify-content: flex-end;
}
</style>
