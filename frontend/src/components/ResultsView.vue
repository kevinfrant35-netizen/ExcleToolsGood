<template>
  <div class="results-container">
    <div class="header">
      <div class="stats">
        <div class="stat-item">
          <div class="value">{{ stats.completed }}</div>
          <div class="label">已处理</div>
        </div>
        <div class="stat-item">
          <div class="value">{{ stats.remaining }}</div>
          <div class="label">未处理</div>
        </div>
      </div>
      <div class="actions">
        <el-button @click="$emit('back')">返回工作台</el-button>
        <el-button type="success" @click="downloadExport">导出 Excel</el-button>
      </div>
    </div>

    <div class="table-area">
      <el-table :data="tableData" style="width: 100%" v-loading="loading" empty-text="暂无数据">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="call_number" label="索书号" width="120" />
        
        <!-- Added Columns -->
        <el-table-column prop="title" label="题名卷数" min-width="150" show-overflow-tooltip />
        <el-table-column prop="author" label="撰者" min-width="100" show-overflow-tooltip />
        <el-table-column prop="volume" label="册数" width="100" show-overflow-tooltip />
        <el-table-column prop="version" label="版本" min-width="150" show-overflow-tooltip />
        
        <el-table-column prop="updated_at" label="处理时间" width="160">
          <template #default="scope">
            {{ formatDate(scope.row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="scope">
            <el-button size="small" @click="$emit('edit-item', scope.row.id)">修改</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination">
        <el-pagination
          background
          layout="prev, pager, next"
          :total="total"
          :page-size="pageSize"
          @current-change="handlePageChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const emit = defineEmits(['back', 'edit-item'])

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const pageSize = 20
const currentPage = ref(1)
const stats = ref({ completed: 0, remaining: 0 })

const fetchData = async (page = 1) => {
  loading.value = true
  try {
    const { data } = await axios.get('/api/results', {
      params: { page, limit: pageSize }
    })
    tableData.value = data.items
    total.value = data.total
    currentPage.value = page
    
    // Also fetch stats
    const statsRes = await axios.get('/api/work-stats')
    stats.value = statsRes.data
    
  } catch (error) {
    ElMessage.error('加载结果失败')
  } finally {
    loading.value = false
  }
}

const handlePageChange = (page) => {
  fetchData(page)
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN')
}

const downloadExport = async () => {
  try {
    const response = await axios.get('/api/export', { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    // Try to get filename from header or generate one
    link.setAttribute('download', `对比结果导出_${new Date().getTime()}.xlsx`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped lang="scss">
.results-container {
  max-width: 1200px;
  margin: 0 auto;
  background: #fff;
  border-radius: 20px;
  padding: 30px;
  box-shadow: 0 4px 24px rgba(0,0,0,0.04);
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  
  .stats {
    display: flex;
    gap: 30px;
    
    .stat-item {
      text-align: center;
      .value {
        font-size: 24px;
        font-weight: 600;
        color: #1d1d1f;
      }
      .label {
        font-size: 13px;
        color: #86868b;
        text-transform: uppercase;
      }
    }
  }
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
</style>
