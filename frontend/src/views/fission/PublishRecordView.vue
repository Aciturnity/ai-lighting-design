<template>
  <div class="h-full bg-gray-50 flex flex-col p-4">
    <!-- 头部区域 -->
    <div class="bg-white px-6 py-4 mb-4 rounded-xl shadow-sm border border-gray-100 flex justify-between items-center transition-all hover:shadow-md">
      <div class="flex items-center gap-4">
        <div 
          class="p-2.5 rounded-xl transition-colors cursor-pointer"
          :class="currentTaskId !== undefined ? 'bg-blue-50 text-blue-600 hover:bg-blue-100' : 'bg-gray-100 text-gray-500'"
          @click="currentTaskId !== undefined ? handleBackToFolders() : null"
        >
           <el-icon size="20" v-if="currentTaskId !== undefined"><Back /></el-icon>
           <el-icon size="20" v-else><List /></el-icon>
        </div>
        <div>
          <h1 class="text-lg font-bold text-gray-800 tracking-tight flex items-center gap-2">
            {{ currentTaskId !== undefined ? `原笔记 ID: ${currentSourceNoteId || '未知'}` : '发布记录' }}
            <span v-if="currentTaskId !== undefined" class="px-2 py-0.5 bg-blue-50 text-blue-600 text-xs rounded-full border border-blue-100 font-normal">详情模式</span>
          </h1>
          <p class="text-xs text-gray-400 mt-1">管理已上传素材的发布状态与详情</p>
        </div>
      </div>
      
      <div class="flex gap-3 items-center">
        <!-- 搜索框 -->
        <div v-if="currentTaskId === undefined" class="flex items-center gap-2 mr-2 bg-gray-50 p-1 rounded-lg border border-gray-100 focus-within:ring-2 focus-within:ring-blue-100 focus-within:border-blue-300 transition-all">
           <el-input
             v-model="folderKeyword"
             placeholder="搜索原笔记标题或ID"
             style="width: 220px"
             class="!border-none"
             clearable
             @clear="handleFolderSearch"
             @keyup.enter="handleFolderSearch"
           >
             <template #prefix>
               <el-icon class="text-gray-400"><Search /></el-icon>
             </template>
           </el-input>
           <el-button type="primary" size="small" @click="handleFolderSearch" class="!px-4 !rounded-md">搜索</el-button>
        </div>

        <template v-if="currentTaskId !== undefined">
          <el-button 
            type="primary" 
            :disabled="selectedRows.length === 0"
            @click="handleBatchPublish"
            plain
            class="!rounded-lg"
          >
            <el-icon class="mr-1.5"><Upload /></el-icon>
            发布广告素材
          </el-button>
          <el-button 
            type="success" 
            :disabled="selectedRows.length === 0"
            @click="handleBatchPublishBoluo"
            plain
            class="!rounded-lg"
          >
            <el-icon class="mr-1.5"><Promotion /></el-icon>
            发送至客户二维码
          </el-button>
          <div class="w-px h-6 bg-gray-200 mx-1"></div>
          <el-button @click="loadData" :loading="loading" icon="Refresh" circle plain />
        </template>
        <template v-else>
           <div class="w-px h-6 bg-gray-200 mx-1"></div>
           <el-button 
             type="warning" 
             plain 
             :loading="syncLoading" 
             @click="handleSyncStatus"
             class="!rounded-lg mr-2"
           >
             <el-icon class="mr-1"><RefreshRight /></el-icon>
             同步笔记ID
           </el-button>
           <el-button @click="loadFolders" :loading="folderLoading" icon="Refresh" circle plain />
        </template>
      </div>
    </div>

    <!-- 文件夹列表视图 -->
    <el-card v-if="currentTaskId === undefined" class="flex-1 border-0 shadow-sm flex flex-col overflow-hidden" :body-style="{ padding: '0', height: '100%', display: 'flex', flexDirection: 'column' }">
       <div class="flex-1 overflow-auto">
         <el-table 
           :data="folderList" 
           v-loading="folderLoading" 
           style="width: 100%" 
           :header-cell-style="{ background: '#f8fafc', color: '#475569', fontWeight: '600' }"
           height="100%"
           @row-click="handleEnterFolder"
           class="cursor-pointer"
         >
          <el-table-column label="封面" width="100" align="center">
            <template #default="{ row }">
              <div class="w-16 h-16 bg-gray-100 rounded-lg overflow-hidden border border-gray-200 mx-auto group shadow-sm">
                <el-image 
                  v-if="row.cover"
                  :src="row.cover" 
                  class="w-full h-full transition-transform duration-300 group-hover:scale-110" 
                  fit="cover"
                  :preview-src-list="[row.cover]"
                  preview-teleported
                  hide-on-click-modal
                  @click.stop
                />
                <div v-else class="w-full h-full flex items-center justify-center text-gray-300">
                  <el-icon size="24"><Folder /></el-icon>
                </div>
              </div>
            </template>
          </el-table-column>
          
           <el-table-column prop="original_title" label="原笔记信息" min-width="240" align="center">
              <template #default="{ row }">
                 <div class="flex flex-col justify-center items-center h-16">
                   <div class="font-bold text-gray-800 text-sm leading-tight truncate mb-1.5 px-2" :title="row.original_title">{{ row.original_title || '暂无标题' }}</div>
                   <div v-if="row.source_note_id" class="flex items-center gap-2 text-xs text-gray-400">
                     <span class="bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded text-[10px] font-medium">ID</span>
                     <span class="font-mono">{{ row.source_note_id }}</span>
                   </div>
                 </div>
              </template>
            </el-table-column>
            
            <el-table-column label="笔记ID同步" width="150" align="center">
              <template #default="{ row }">
                <div class="inline-flex flex-col items-center justify-center bg-blue-50 text-blue-600 px-4 py-1.5 rounded-lg border border-blue-100 min-w-[4rem]">
                   <span class="font-bold text-lg leading-none">{{ row.synced_count || 0 }}<span class="text-blue-300 mx-1">/</span>{{ row.count }}</span>
                   <span class="text-[10px] scale-90 opacity-80 mt-0.5">已同步</span>
                </div>
              </template>
            </el-table-column>

            <el-table-column label="发布状态" min-width="280" align="center">
               <template #default="{ row }">
                 <div class="flex flex-col gap-2 py-1 px-4">
                    <!-- 广告素材统计 -->
                    <div class="flex items-center gap-3 text-xs justify-center">
                       <span class="text-gray-400 w-14 text-right whitespace-nowrap">广告素材</span>
                       <div class="flex items-center gap-2 w-32">
                         <el-progress 
                           :percentage="row.count ? Math.round((row.success_count / row.count) * 100) : 0" 
                           :stroke-width="6"
                           :show-text="false"
                           class="!w-16"
                           color="#10b981"
                         />
                         <span class="text-gray-600 scale-90 whitespace-nowrap">{{ row.success_count }} / {{ row.count }}</span>
                         <span v-if="row.fail_count > 0" class="text-red-500 scale-90 ml-1">{{ row.fail_count }} 失败</span>
                       </div>
                    </div>
                    <!-- 二维码统计 -->
                    <div class="flex items-center gap-3 text-xs justify-center">
                       <span class="text-gray-400 w-14 text-right whitespace-nowrap">扫码发布</span>
                       <div class="flex items-center gap-2 w-32">
                         <el-progress 
                           :percentage="row.count ? Math.round((row.boluo_success_count / row.count) * 100) : 0" 
                           :stroke-width="6"
                           :show-text="false"
                           class="!w-16"
                           color="#10b981"
                         />
                         <span class="text-gray-600 scale-90 whitespace-nowrap">{{ row.boluo_success_count }} / {{ row.count }}</span>
                         <span v-if="row.boluo_fail_count > 0" class="text-red-500 scale-90 ml-1">{{ row.boluo_fail_count }} 失败</span>
                       </div>
                    </div>
                 </div>
               </template>
            </el-table-column>
           
           <el-table-column prop="latest_time" label="最后更新" width="160" align="center">
             <template #default="{ row }">
               <div class="text-gray-400 text-xs flex flex-col items-center gap-1">
                 <span>{{ formatTime(row.latest_time).split(' ')[0] }}</span>
                 <span class="scale-90 opacity-70">{{ formatTime(row.latest_time).split(' ')[1] }}</span>
               </div>
             </template>
           </el-table-column>
           
           <el-table-column label="操作" width="120" align="center" fixed="right">
             <template #default="{ row }">
               <el-button link type="primary" @click.stop="handleEnterFolder(row)">
                 详情
               </el-button>
             </template>
           </el-table-column>
           
           <template #empty>
             <div class="py-10 flex flex-col items-center justify-center text-gray-400">
               <el-icon size="48" class="mb-4 opacity-50"><FolderDelete /></el-icon>
               <p>暂无发布记录</p>
             </div>
           </template>
         </el-table>
       </div>
       
       <!-- 文件夹分页 -->
       <div class="p-4 border-t border-gray-100 flex justify-end bg-white">
        <el-pagination
          v-model:current-page="folderPage"
          v-model:page-size="folderSize"
          :total="folderTotal"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @size-change="handleFolderSizeChange"
          @current-change="handleFolderCurrentChange"
        />
      </div>
    </el-card>

    <!-- 列表卡片 (详情页) -->
    <el-card v-else class="flex-1 border-0 shadow-sm flex flex-col overflow-hidden" :body-style="{ padding: '0', height: '100%', display: 'flex', flexDirection: 'column' }">
      <div class="flex-1 overflow-auto">
        <el-table 
          :data="tableData" 
          v-loading="loading" 
          style="width: 100%" 
          :header-cell-style="{ background: '#f8fafc', color: '#475569', fontWeight: '600' }"
          @selection-change="handleSelectionChange"
          height="100%"
        >
          <el-table-column type="selection" width="50" align="center" />
          <el-table-column label="序号" width="70" align="center">
            <template #default="{ $index }">
              {{ (currentPage - 1) * pageSize + $index + 1 }}
            </template>
          </el-table-column>
          
          <el-table-column label="裂变笔记" min-width="280">
            <template #default="{ row }">
              <div class="flex gap-4 items-start py-2">
                <div class="w-20 h-20 flex-shrink-0 bg-gray-100 rounded-lg overflow-hidden border border-gray-200 shadow-sm group">
                   <el-image 
                    v-if="getFirstImage(row.images)"
                    :src="getFirstImage(row.images)" 
                    class="w-full h-full transition-transform duration-300 group-hover:scale-110" 
                    fit="cover"
                    :preview-src-list="getAllImages(row.images)"
                    preview-teleported
                    hide-on-click-modal
                  />
                  <div v-else class="w-full h-full flex items-center justify-center text-gray-300">
                    <el-icon size="24"><Picture /></el-icon>
                  </div>
                </div>
                <div class="min-w-0 flex-1 flex flex-col h-20">
                  <div class="font-bold text-gray-800 line-clamp-1 leading-tight mb-1" :title="row.title">{{ row.title || '无标题' }}</div>
                  <el-tooltip
                    effect="dark"
                    :content="row.content"
                    placement="top-start"
                    :show-after="300"
                    :disabled="!row.content"
                    popper-class="max-w-[400px]"
                  >
                    <div class="text-xs text-gray-500 leading-relaxed tracking-wide opacity-80 overflow-hidden" style="display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical;">
                      {{ row.content || '暂无正文内容' }}
                    </div>
                  </el-tooltip>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="笔记链接" width="280">
             <template #default="{ row }">
               <div v-if="row.publish_note_id" class="flex items-center gap-2">
                 <span class="font-mono text-blue-600 font-bold bg-blue-50 px-2 py-1 rounded truncate flex-1" :title="row.publish_note_id">{{ row.publish_note_id }}</span>
                 <el-icon class="text-blue-400 cursor-pointer hover:text-blue-600 flex-shrink-0" @click="copyToClipboard(row.publish_note_id)"><CopyDocument /></el-icon>
               </div>
               <div v-else class="text-xs text-gray-400 italic pl-1">暂未关联</div>
             </template>
          </el-table-column>

          <el-table-column label="上传信息" min-width="220">
            <template #default="{ row }">
              <div class="space-y-2 py-1">
                <template v-if="row.temporary_id || row.advertiser_id || row.boluo_store_id">
                  <div v-if="row.temporary_id" class="flex items-center text-xs">
                    <span class="text-gray-500 w-16 flex-shrink-0">临时 ID:</span>
                    <span class="font-mono text-gray-700 bg-gray-50 px-1.5 py-0.5 rounded border border-gray-100 truncate" :title="row.temporary_id">{{ row.temporary_id }}</span>
                  </div>
                  <div v-if="row.advertiser_id" class="flex items-center text-xs">
                    <span class="text-gray-500 w-16 flex-shrink-0">广告主:</span>
                    <span class="font-mono text-gray-700 bg-gray-50 px-1.5 py-0.5 rounded border border-gray-100 truncate">{{ row.advertiser_id }}</span>
                  </div>
                  <div v-if="row.boluo_store_id" class="flex items-center text-xs">
                    <span class="text-gray-500 w-16 flex-shrink-0">二维码 ID:</span>
                    <span class="font-mono text-gray-700 bg-gray-50 px-1.5 py-0.5 rounded border border-gray-100 truncate">{{ row.boluo_store_id }}</span>
                  </div>

                </template>
                <div v-else class="text-xs text-gray-400 italic pl-1">暂无信息</div>
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="created_at" label="上传时间" width="170">
            <template #default="{ row }">
              <span class="text-sm text-gray-600 font-mono">{{ formatTime(row.created_at) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="180" align="center">
            <template #default="{ row }">
              <div class="flex flex-col gap-2 items-start pl-2 py-1">
                 <!-- 广告状态 -->
                 <div class="flex items-center gap-2">
                   <span class="text-xs text-gray-500 w-16 text-right whitespace-nowrap">广告素材:</span>
                   <el-tag v-if="row.status === 1" type="success" size="small" effect="light" round>成功</el-tag>
                   <el-tag v-else-if="row.status === 2" type="danger" size="small" effect="light" round>失败</el-tag>
                   <el-tag v-else type="info" size="small" effect="plain" round>未发</el-tag>
                 </div>
                 <!-- 二维码状态 -->
                 <div class="flex items-center gap-2">
                   <span class="text-xs text-gray-500 w-16 text-right whitespace-nowrap">客户二维码:</span>
                   <el-tag v-if="row.boluo_status === 1" type="success" size="small" effect="light" round>成功</el-tag>
                   <el-tag v-else-if="row.boluo_status === 2" type="danger" size="small" effect="light" round>失败</el-tag>
                   <el-tag v-else type="info" size="small" effect="plain" round>未发</el-tag>
                 </div>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 分页 -->
      <div class="p-4 border-t border-gray-100 flex justify-end bg-white">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 批量发布弹窗 -->
    <el-dialog
      v-model="batchDialogVisible"
      title="批量发布素材"
      width="500px"
      align-center
      class="rounded-lg overflow-hidden"
      :close-on-click-modal="!isBatchPublishing"
      :show-close="!isBatchPublishing"
    >
      <div class="px-2 py-4">
        <div class="mb-6">
          <div class="flex items-center gap-2 mb-3 text-gray-700">
             <el-icon class="text-blue-500"><User /></el-icon>
             <span class="font-medium">广告主配置</span>
          </div>
          <el-input 
            v-model="batchAdvertiserId" 
            placeholder="请输入广告主 ID" 
            size="large"
            :prefix-icon="User"
          >
             <template #append>
               <span class="text-gray-500 text-xs">将发布 {{ selectedRows.length }} 条素材</span>
             </template>
          </el-input>
        </div>
        
        <div v-if="isBatchPublishing" class="bg-gray-50 rounded-lg p-4 border border-gray-100">
          <div class="flex justify-between items-center mb-3">
            <span class="text-sm font-bold text-gray-700">正在发布...</span>
            <span class="text-xs font-mono bg-white px-2 py-0.5 rounded border border-gray-200 text-blue-600">
              {{ batchProgress }} / {{ batchTotal }}
            </span>
          </div>
          <el-progress 
            :percentage="batchTotal > 0 ? Math.floor((batchProgress / batchTotal) * 100) : 0" 
            :stroke-width="12"
            striped
            striped-flow
            :status="batchProgress === batchTotal ? 'success' : ''"
          />
          <div class="flex gap-4 mt-3 text-xs">
             <div class="flex items-center gap-1 text-green-600">
               <el-icon><CircleCheckFilled /></el-icon> 成功: {{ batchSuccessCount }}
             </div>
             <div class="flex items-center gap-1 text-red-500">
               <el-icon><CircleCloseFilled /></el-icon> 失败: {{ batchFailCount }}
             </div>
          </div>
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="batchDialogVisible = false" :disabled="isBatchPublishing" size="large">取消</el-button>
          <el-button type="primary" @click="confirmBatchPublish" :loading="isBatchPublishing" size="large">
            {{ isBatchPublishing ? '发布中...' : '开始发布' }}
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 菠萝批量发布弹窗 -->
    <el-dialog
      v-model="boluoBatchDialogVisible"
      title="发布到小红书"
      width="600px"
      align-center
      class="rounded-lg overflow-hidden"
      :close-on-click-modal="!isBoluoBatchPublishing"
      :show-close="!isBoluoBatchPublishing"
    >
      <div class="px-4 py-4">
        <div class="mb-6">
          <div class="flex items-center justify-between mb-3 text-gray-700">
             <div class="flex items-center gap-2">
               <el-icon class="text-green-500"><Shop /></el-icon>
               <span class="font-medium">选择店铺</span>
             </div>
             <el-button link type="primary" size="small" @click="openStoreManager">
               <el-icon class="mr-1"><Setting /></el-icon>管理二维码
             </el-button>
          </div>
          
          <el-select 
            v-model="selectedStoreId" 
            placeholder="请选择要发布的店铺" 
            size="large"
            class="w-full"
            filterable
            @change="handleStoreChange"
          >
            <el-option
              v-for="item in storeList"
              :key="item.id"
              :label="item.store_name"
              :value="item.id"
            >
              <div class="flex items-center justify-between">
                <span>{{ item.store_name }}</span>
                <span class="text-gray-400 text-xs font-mono ml-2">ID: {{ item.store_id }}</span>
              </div>
            </el-option>
          </el-select>

          <!-- 店铺详情展示 -->
          <div v-if="currentStore" class="mt-4 p-4 bg-green-50 rounded-lg border border-green-100 flex gap-4">
             <div v-if="currentStore.qrcode_url" class="w-24 h-24 bg-white p-1 rounded border border-gray-200 flex-shrink-0">
               <el-image :src="currentStore.qrcode_url" class="w-full h-full" fit="contain" :preview-src-list="[currentStore.qrcode_url]" hide-on-click-modal />
             </div>
             <div class="flex-1 min-w-0 flex flex-col justify-center space-y-2">
               <div class="flex items-center gap-2">
                 <span class="text-gray-500 text-sm w-16">商户名称:</span>
                 <span class="font-medium text-gray-800">{{ currentStore.store_name }}</span>
               </div>
               <div class="flex items-center gap-2">
                 <span class="text-gray-500 text-sm w-16">Store ID:</span>
                 <span class="font-mono text-gray-700 bg-white px-1.5 rounded border border-gray-200 text-xs">{{ currentStore.store_id }}</span>
               </div>
               <div v-if="currentStore.service_type" class="flex items-center gap-2">
                 <span class="text-gray-500 text-sm w-16">产品服务:</span>
                 <span class="text-gray-600 text-sm truncate" :title="currentStore.service_type">{{ currentStore.service_type }}</span>
               </div>
             </div>
          </div>
        </div>
        
        <div class="text-gray-500 text-sm flex items-center justify-end">
           将发布 <span class="font-bold text-green-600 mx-1">{{ selectedRows.length }}</span> 条素材
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="boluoBatchDialogVisible = false" :disabled="isBoluoBatchPublishing" size="large">取消</el-button>
          <el-button type="primary" @click="confirmBatchPublishBoluo" :loading="isBoluoBatchPublishing" size="large" :disabled="!selectedStoreId">
            {{ isBoluoBatchPublishing ? '发布中...' : '开始发布' }}
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 店铺管理弹窗 -->
    <el-dialog
      v-model="storeManagerVisible"
      title="店铺管理"
      width="800px"
      align-center
      append-to-body
    >
      <div class="mb-4">
        <el-button type="primary" @click="handleAddStore">
          <el-icon class="mr-1"><Plus /></el-icon>新增店铺
        </el-button>
      </div>
      
      <el-table :data="storeList" border style="width: 100%" v-loading="storeLoading" max-height="400">
        <el-table-column prop="store_name" label="商户名称" min-width="150" />
        <el-table-column prop="store_id" label="Store ID" width="120" />
        <el-table-column label="二维码" width="80" align="center">
          <template #default="{ row }">
            <el-image 
              v-if="row.qrcode_url" 
              :src="row.qrcode_url" 
              class="w-8 h-8 rounded border border-gray-200" 
              :preview-src-list="[row.qrcode_url]"
              preview-teleported
              fit="cover"
              hide-on-click-modal
            />
          </template>
        </el-table-column>
        <el-table-column prop="service_type" label="产品服务" min-width="120" show-overflow-tooltip />
        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleEditStore(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="handleDeleteStore(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 店铺编辑/新增弹窗 -->
    <el-dialog
      v-model="storeEditVisible"
      :title="isEditStore ? '编辑店铺' : '新增店铺'"
      width="500px"
      align-center
      append-to-body
    >
      <el-form :model="storeForm" label-width="100px" ref="storeFormRef" :rules="storeRules">
        <el-form-item label="商户名称" prop="store_name">
          <el-input v-model="storeForm.store_name" placeholder="请输入商户名称" />
        </el-form-item>
        <el-form-item label="Store ID" prop="store_id">
          <el-input v-model="storeForm.store_id" placeholder="请输入菠萝平台 Store ID" />
        </el-form-item>
        <el-form-item label="二维码图片" prop="qrcode_url">
          <div class="flex flex-col">
            <el-upload
              class="qrcode-uploader"
              drag
              action="#"
              :show-file-list="false"
              :http-request="handleUploadQrcode"
              :before-upload="beforeAvatarUpload"
            >
              <img v-if="storeForm.qrcode_url" :src="storeForm.qrcode_url" class="w-full h-full object-contain" />
              <div v-else class="flex flex-col items-center justify-center h-full w-full">
                <el-icon class="text-3xl text-gray-300 mb-1"><UploadFilled /></el-icon>
                <div class="text-xs text-gray-400">点击或拖拽上传</div>
              </div>
            </el-upload>
            <div class="text-xs text-gray-400 mt-1">支持 JPG/PNG，不超过 5MB</div>
          </div>
        </el-form-item>
        <el-form-item label="产品服务" prop="service_type">
          <el-input v-model="storeForm.service_type" type="textarea" :rows="3" placeholder="请输入产品服务描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="storeEditVisible = false">取消</el-button>
          <el-button type="primary" @click="submitStoreForm" :loading="isStoreSubmitting">确定</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, reactive } from 'vue'
import { Picture, Refresh, Upload, List, CopyDocument, User, CircleCheckFilled, CircleCloseFilled, Document, Promotion, Shop, Setting, Plus, UploadFilled, Folder, Back, FolderDelete, RefreshRight } from '@element-plus/icons-vue'
import { listPublishRecords, type PublishRecordItem, updatePublishRecord, batchPublishBoluo, listPublishFolders, type PublishFolderItem, syncPublishStatus } from '@/api/publish'
import { listStores, createStore, updateStore, deleteStore, uploadStoreQrcode, type StoreInfo } from '@/api/store'
import { saveAdMaterialNote } from '@/api/generate'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules, type UploadRequestOptions, type UploadProps } from 'element-plus'
import dayjs from 'dayjs'

// 文件夹相关
const folderLoading = ref(false)
const folderList = ref<PublishFolderItem[]>([])
const folderTotal = ref(0)
const folderPage = ref(1)
const folderSize = ref(20)
const folderKeyword = ref('')
const currentTaskId = ref<string | null | undefined>(undefined) // undefined表示在文件夹列表页，null表示未归类任务，string表示具体任务
const currentSourceNoteId = ref<string | undefined>(undefined)
const syncLoading = ref(false)

const handleSyncStatus = async () => {
  syncLoading.value = true
  try {
    const res = await syncPublishStatus()
    ElMessage.success(`同步完成，共更新 ${res.data.synced_count} 条记录`)
    // 刷新当前列表
    if (currentTaskId.value === undefined) {
      loadFolders()
    } else {
      loadData()
    }
  } catch (e) {
    console.error(e)
    ElMessage.error('同步失败')
  } finally {
    syncLoading.value = false
  }
}

// 详情列表相关
const loading = ref(false)
const tableData = ref<PublishRecordItem[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 批量发布相关
const selectedRows = ref<PublishRecordItem[]>([])
const batchDialogVisible = ref(false)
const batchAdvertiserId = ref('')
const isBatchPublishing = ref(false)
const batchProgress = ref(0)
const batchTotal = ref(0)
const batchSuccessCount = ref(0)
const batchFailCount = ref(0)

// 菠萝批量发布
const boluoBatchDialogVisible = ref(false)
const selectedStoreId = ref<number | undefined>(undefined)
const isBoluoBatchPublishing = ref(false)
const storeList = ref<StoreInfo[]>([])
const storeLoading = ref(false)

// 店铺管理相关
const storeManagerVisible = ref(false)
const storeEditVisible = ref(false)
const isEditStore = ref(false)
const isStoreSubmitting = ref(false)
const storeFormRef = ref<FormInstance>()

const storeForm = reactive({
  id: 0,
  store_id: '',
  store_name: '',
  qrcode_url: '',
  service_type: ''
})

const storeRules = reactive<FormRules>({
  store_name: [{ required: true, message: '请输入商户名称', trigger: 'blur' }],
  store_id: [{ required: true, message: '请输入 Store ID', trigger: 'blur' }]
})

const currentStore = computed(() => {
  return storeList.value.find(s => s.id === selectedStoreId.value)
})

onMounted(() => {
  loadFolders()
  loadStoreList()
})

// 加载文件夹列表
const loadFolders = async () => {
  folderLoading.value = true
  try {
    const res = await listPublishFolders(folderPage.value, folderSize.value, folderKeyword.value)
    folderList.value = res.data.items
    folderTotal.value = res.data.total
  } catch (e) {
    console.error(e)
    ElMessage.error('加载任务列表失败')
  } finally {
    folderLoading.value = false
  }
}

const handleFolderSearch = () => {
  folderPage.value = 1
  loadFolders()
}

// 进入文件夹
const handleEnterFolder = (folder: PublishFolderItem) => {
  currentTaskId.value = folder.real_task_id
  currentSourceNoteId.value = folder.source_note_id
  currentPage.value = 1
  loadData()
}

// 返回文件夹列表
const handleBackToFolders = () => {
  currentTaskId.value = undefined
  currentSourceNoteId.value = undefined
  tableData.value = []
  selectedRows.value = []
  loadFolders()
}

// 文件夹分页
const handleFolderSizeChange = (val: number) => {
  folderSize.value = val
  loadFolders()
}
const handleFolderCurrentChange = (val: number) => {
  folderPage.value = val
  loadFolders()
}

// 加载详情数据
const loadData = async () => {
  loading.value = true
  try {
    const res = await listPublishRecords(currentPage.value, pageSize.value, currentTaskId.value)
    tableData.value = res.data.items
    total.value = res.data.total
  } catch (e) {
    console.error(e)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleSizeChange = (val: number) => {
  pageSize.value = val
  loadData()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  loadData()
}

const loadStoreList = async () => {
  try {
    storeLoading.value = true
    const res = await listStores()
    storeList.value = res.data
  } catch (error) {
    console.error('Fetch stores failed', error)
  } finally {
    storeLoading.value = false
  }
}

const handleBatchPublishBoluo = () => {
  if (selectedRows.value.length === 0) {
    ElMessage.warning('请先选择要发布的记录')
    return
  }
  
  loadStoreList() // 每次打开都刷新一下列表
  selectedStoreId.value = undefined
  boluoBatchDialogVisible.value = true
}

const handleStoreChange = (val: number) => {
  // selectedStoreId 已经更新，currentStore 会自动计算
}

const openStoreManager = () => {
  storeManagerVisible.value = true
  loadStoreList()
}

const handleAddStore = () => {
  isEditStore.value = false
  storeForm.id = 0
  storeForm.store_id = ''
  storeForm.store_name = ''
  storeForm.qrcode_url = ''
  storeForm.service_type = ''
  storeEditVisible.value = true
}

const handleEditStore = (row: StoreInfo) => {
  isEditStore.value = true
  storeForm.id = row.id
  storeForm.store_id = row.store_id
  storeForm.store_name = row.store_name
  storeForm.qrcode_url = row.qrcode_url || ''
  storeForm.service_type = row.service_type || ''
  storeEditVisible.value = true
}

const handleDeleteStore = async (row: StoreInfo) => {
  try {
    await ElMessageBox.confirm('确定要删除该店铺吗？', '提示', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    
    await deleteStore(row.id)
    ElMessage.success('删除成功')
    loadStoreList()
    // 如果当前选中的是被删除的，清空选中
    if (selectedStoreId.value === row.id) {
      selectedStoreId.value = undefined
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const submitStoreForm = async () => {
  if (!storeFormRef.value) return
  
  await storeFormRef.value.validate(async (valid) => {
    if (valid) {
      isStoreSubmitting.value = true
      try {
        if (isEditStore.value) {
          await updateStore({
            id: storeForm.id,
            store_id: storeForm.store_id,
            store_name: storeForm.store_name,
            qrcode_url: storeForm.qrcode_url,
            service_type: storeForm.service_type
          })
          ElMessage.success('更新成功')
        } else {
          await createStore({
            store_id: storeForm.store_id,
            store_name: storeForm.store_name,
            qrcode_url: storeForm.qrcode_url,
            service_type: storeForm.service_type
          })
          ElMessage.success('创建成功')
        }
        storeEditVisible.value = false
        loadStoreList()
      } catch (error) {
        ElMessage.error(isEditStore.value ? '更新失败' : '创建失败')
      } finally {
        isStoreSubmitting.value = false
      }
    }
  })
}

const handleUploadQrcode = async (options: UploadRequestOptions) => {
  try {
    const res = await uploadStoreQrcode(options.file)
    storeForm.qrcode_url = res.data.url
    ElMessage.success('上传成功')
  } catch (error) {
    ElMessage.error('上传失败')
    console.error(error)
  }
}

const beforeAvatarUpload: UploadProps['beforeUpload'] = (rawFile) => {
  if (['image/jpeg', 'image/png', 'image/webp', 'image/jpg'].indexOf(rawFile.type) === -1) {
    ElMessage.error('图片格式仅支持 JPG/PNG/WEBP')
    return false
  } else if (rawFile.size / 1024 / 1024 > 5) {
    ElMessage.error('图片大小不能超过 5MB!')
    return false
  }
  return true
}

const confirmBatchPublishBoluo = async () => {
  if (!selectedStoreId.value) {
    ElMessage.warning('请选择店铺')
    return
  }
  
  const store = storeList.value.find(s => s.id === selectedStoreId.value)
  if (!store) {
    ElMessage.error('无效的店铺')
    return
  }
  
  isBoluoBatchPublishing.value = true
  try {
    const ids = selectedRows.value.map(r => r.id)
    // 传递 store.store_id (实际的菠萝平台ID)
    const res = await batchPublishBoluo(ids, Number(store.store_id))
    
    const { success_count, fail_count, results } = res.data
    
    if (fail_count === 0) {
      ElMessage.success(`成功发布 ${success_count} 条素材到客户小红书平台`)
      boluoBatchDialogVisible.value = false
    } else {
      ElMessage.warning(`发布完成：成功 ${success_count} 条，失败 ${fail_count} 条`)
      console.warn('Batch publish results:', results)
    }
    loadData()
  } catch (e) {
    console.error('Batch publish boluo failed', e)
    ElMessage.error('批量发布请求失败')
  } finally {
    isBoluoBatchPublishing.value = false
  }
}

const handleSelectionChange = (val: PublishRecordItem[]) => {
  selectedRows.value = val
}

const handleBatchPublish = () => {
  if (selectedRows.value.length === 0) {
    ElMessage.warning('请先选择要发布的记录')
    return
  }
  
  // 如果选中的记录中已经有广告主ID，可以尝试取第一个作为默认值
  const firstId = selectedRows.value.find(r => r.advertiser_id)?.advertiser_id
  if (firstId) {
    batchAdvertiserId.value = firstId
  }
  
  // 重置计数器
  batchProgress.value = 0
  batchSuccessCount.value = 0
  batchFailCount.value = 0
  
  batchDialogVisible.value = true
}

const confirmBatchPublish = async () => {
  if (!batchAdvertiserId.value) {
    ElMessage.warning('请输入广告主 ID')
    return
  }
  
  isBatchPublishing.value = true
  batchProgress.value = 0
  batchSuccessCount.value = 0
  batchFailCount.value = 0
  batchTotal.value = selectedRows.value.length
  
  for (const item of selectedRows.value) {
    try {
      // 解析图片
      let images: string[] = []
      try {
        images = JSON.parse(item.images || '[]')
      } catch {
        images = []
      }
      
      const resp = await saveAdMaterialNote(
        batchAdvertiserId.value,
        images,
        item.title || '',
        item.content || ''
      )

      // 上传成功后更新记录
      if (resp.success && resp.data?.temporaryInfo.temporaryId) {
        await updatePublishRecord({
          fission_id: item.fission_id,
          temporary_id: resp.data.temporaryInfo.temporaryId,
          advertiser_id: batchAdvertiserId.value, 
          status: 1
        })
        batchSuccessCount.value++
      } else {
        console.warn(`发布失败 [ID: ${item.id}]:`, resp)
        // 记录失败状态
        await updatePublishRecord({
          fission_id: item.fission_id,
          status: 2 // 发布失败
        })
        batchFailCount.value++
      }
    } catch (e) {
      console.error(`Failed to publish record ${item.id}`, e)
      // 记录失败状态
      try {
        await updatePublishRecord({
          fission_id: item.fission_id,
          status: 2 // 发布失败
        })
      } catch (err) {
        console.error('Failed to update failure status', err)
      }
      batchFailCount.value++
    } finally {
      batchProgress.value++
    }
  }
  
  isBatchPublishing.value = false
  batchDialogVisible.value = false
  
  if (batchFailCount.value === 0) {
    ElMessage.success(`成功发布 ${batchSuccessCount.value} 条素材`)
  } else {
    ElMessage.warning(`发布完成：成功 ${batchSuccessCount.value} 条，失败 ${batchFailCount.value} 条`)
  }
  
  loadData()
}

const formatTime = (time: string) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

const getFirstImage = (jsonStr?: string) => {
  try {
    const arr = JSON.parse(jsonStr || '[]')
    return arr[0] || ''
  } catch {
    return ''
  }
}

const getAllImages = (jsonStr?: string) => {
  try {
    return JSON.parse(jsonStr || '[]')
  } catch {
    return []
  }
}

const copyToClipboard = async (text: string) => {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('复制成功')
  } catch (err) {
    ElMessage.error('复制失败')
  }
}
</script>

<style scoped>
:deep(.el-table__header) {
  font-weight: 600;
}

.qrcode-uploader {
  width: 120px;
  height: 120px;
  display: block;
}

.qrcode-uploader :deep(.el-upload) {
  width: 100%;
  height: 100%;
}

.qrcode-uploader :deep(.el-upload-dragger) {
  width: 100%;
  height: 100%;
  padding: 0;
  display: flex;
  justify-content: center;
  align-items: center;
  border-color: #e5e7eb; /* gray-200 */
  border-style: dashed;
  background-color: #f9fafb; /* gray-50 */
  border-radius: 0.5rem; /* rounded-lg */
  overflow: hidden;
  transition: all 0.3s;
}

.qrcode-uploader :deep(.el-upload-dragger:hover) {
  border-color: #409eff;
  background-color: #fff;
}

.qrcode-uploader :deep(.el-upload-dragger.is-dragover) {
  background-color: #ecf5ff;
  border-color: #409eff;
}
</style>
