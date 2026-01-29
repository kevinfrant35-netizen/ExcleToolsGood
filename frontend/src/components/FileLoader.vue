<template>
  <div class="loader-container mac-style">
    <div class="header">
      <h2>数据导入</h2>
      <p class="subtitle">请选择您的主表和对比表开始工作。</p>
    </div>

    <div class="files-area">
      <!-- Main Table Selection -->
      <div class="file-card" :class="{ 'has-file': mainFile }">
        <div class="card-icon">
          <el-icon :size="32" color="#007aff"><Document /></el-icon>
        </div>
        <div class="card-content">
          <span class="label">主表文件</span>
          <span class="filename" v-if="mainFile">
            {{ formatFilename(mainFile.name) }}
            <el-tag v-if="mainFile.server" size="small" type="info" effect="plain" class="server-tag">已加载</el-tag>
          </span>
          <span class="placeholder" v-else>未选择文件</span>
        </div>
        <div class="card-actions">
          <el-button v-if="!mainFile" type="primary" plain round @click="triggerSelect('main')">选择文件</el-button>
          <el-button v-else type="danger" circle text @click="removeFile('main')">
             <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <input type="file" ref="mainInput" accept=".xlsx,.xls" style="display: none" @change="handleFileChange($event, 'main')" />
      </div>

      <!-- Compare Table Selection -->
      <div class="file-card" :class="{ 'has-file': compareFile }">
        <div class="card-icon">
          <el-icon :size="32" color="#34c759"><DocumentCopy /></el-icon>
        </div>
        <div class="card-content">
          <span class="label">对比表文件</span>
          <span class="filename" v-if="compareFile">
            {{ formatFilename(compareFile.name) }}
            <el-tag v-if="compareFile.server" size="small" type="info" effect="plain" class="server-tag">已加载</el-tag>
          </span>
          <span class="placeholder" v-else>未选择文件</span>
        </div>
        <div class="card-actions">
          <el-button v-if="!compareFile" type="success" plain round @click="triggerSelect('compare')">选择文件</el-button>
          <el-button v-else type="danger" circle text @click="removeFile('compare')">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <input type="file" ref="compareInput" accept=".xlsx,.xls" style="display: none" @change="handleFileChange($event, 'compare')" />
      </div>
    </div>

    <div class="action-footer">
      <div v-if="hasServerFiles" class="reset-hint">
        <el-icon><InfoFilled /></el-icon>
        <span>注意：重新加载将清空相应表格的现有数据</span>
      </div>
      <el-button type="primary" size="large" round class="confirm-btn" :disabled="!canUpload || loading" @click="startUpload">
        {{ loading ? '正在处理中...' : (hasNewFiles ? '确认覆盖加载' : '开始对比') }}
      </el-button>
      
      <el-button v-if="hasServerFiles && !loading" type="danger" link @click="clearAllData">
        清空所有数据
      </el-button>
    </div>

    <!-- Progress Section -->
    <transition name="fade">
      <div v-if="loading || processingComplete" class="progress-section">
        <div class="progress-item" v-if="uploadingMain">
          <div class="progress-info">
            <span>主表处理进度</span>
            <span>{{ progress.main.percent }}%</span>
          </div>
          <el-progress :percentage="progress.main.percent" :status="getProgressStatus(progress.main)" :show-text="false" />
        </div>
        <div class="progress-item" v-if="uploadingCompare">
          <div class="progress-info">
            <span>对比表处理进度</span>
            <span>{{ progress.compare.percent }}%</span>
          </div>
          <el-progress :percentage="progress.compare.percent" :status="getProgressStatus(progress.compare)" :show-text="false" />
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const mainFile = ref(null)
const compareFile = ref(null)
const mainInput = ref(null)
const compareInput = ref(null)
const loading = ref(false)
const processingComplete = ref(false)
const uploadingMain = ref(false)
const uploadingCompare = ref(false)

const progress = ref({
  main: { percent: 0, status: 'idle' },
  compare: { percent: 0, status: 'idle' }
})

const canUpload = computed(() => mainFile.value && compareFile.value)
const hasNewFiles = computed(() => (mainFile.value && !mainFile.value.server) || (compareFile.value && !compareFile.value.server))
const hasServerFiles = computed(() => (mainFile.value && mainFile.value.server) || (compareFile.value && compareFile.value.server))

const triggerSelect = (type) => {
  if (type === 'main') mainInput.value.click()
  else compareInput.value.click()
}

const handleFileChange = (event, type) => {
  const file = event.target.files[0]
  if (!file) return
  
  if (type === 'main') mainFile.value = file
  else compareFile.value = file
  
  // Reset input value to allow re-selecting same file
  event.target.value = ''
}

const removeFile = (type) => {
  if (loading.value) return
  if (type === 'main') mainFile.value = null
  else compareFile.value = null
}

const formatFilename = (path) => {
  if (!path) return ''
  // If it's a full path (from server), just show filename
  return path.split(/[\\/]/).pop().replace(/^(main_|compare_)/, '')
}

const getProgressStatus = (p) => {
  if (p.status === 'error') return 'exception'
  if (p.status === 'completed') return 'success'
  return ''
}

// Check existing files on mount
const checkExistingFiles = async () => {
  try {
    const { data } = await axios.get('/api/files-status')
    if (data.main) {
      mainFile.value = { name: data.main.filename, server: true }
    }
    if (data.compare) {
      compareFile.value = { name: data.compare.filename, server: true }
    }
  } catch (e) {
    console.error(e)
  }
}

let pollInterval = null

const startUpload = async () => {
  if (!canUpload.value) return
  
  // If no new files, just emit complete
  if (!hasNewFiles.value) {
    emit('load-complete')
    return
  }

  loading.value = true
  processingComplete.value = false
  uploadingMain.value = false
  uploadingCompare.value = false
  
  try {
    // Only upload if it's a new file (not from server)
    if (!mainFile.value.server) {
      uploadingMain.value = true
      const formDataMain = new FormData()
      formDataMain.append('file', mainFile.value)
      await axios.post('/api/upload/main', formDataMain)
    }
    
    if (!compareFile.value.server) {
      uploadingCompare.value = true
      const formDataCompare = new FormData()
      formDataCompare.append('file', compareFile.value)
      await axios.post('/api/upload/compare', formDataCompare)
    }
    
    // Start Polling
    pollInterval = setInterval(checkProgress, 1000)
    
  } catch (error) {
    console.error(error)
    ElMessage.error('上传失败: ' + error.message)
    loading.value = false
  }
}

const checkProgress = async () => {
  try {
    const { data } = await axios.get('/api/progress')
    progress.value = data
    
    let mainDone = !uploadingMain.value || data.main.status === 'completed'
    let compareDone = !uploadingCompare.value || data.compare.status === 'completed'
    
    let mainError = uploadingMain.value && data.main.status === 'error'
    let compareError = uploadingCompare.value && data.compare.status === 'error'
    
    if (mainDone && compareDone) {
      clearInterval(pollInterval)
      loading.value = false
      processingComplete.value = true
      ElMessage.success('数据加载成功！')
      emit('load-complete')
    }
    
    if (mainError || compareError) {
       clearInterval(pollInterval)
       loading.value = false
       ElMessage.error('处理过程中发生错误，请检查日志。')
    }
    
  } catch (e) {
    console.error(e)
  }
}

const clearAllData = async () => {
  try {
    await ElMessageBox.confirm('确定要清空所有数据吗？此操作不可恢复。', '警告', {
      confirmButtonText: '确定清空',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await axios.post('/api/reset-all')
    mainFile.value = null
    compareFile.value = null
    ElMessage.success('数据已清空')
  } catch (e) {
    if (e !== 'cancel') {
      console.error(e)
    }
  }
}

const emit = defineEmits(['load-complete'])

onMounted(() => {
  checkExistingFiles()
})
</script>

<style scoped lang="scss">
.loader-container {
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(20px);
  border-radius: 16px;
  padding: 40px;
  max-width: 800px;
  margin: 0 auto;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.04);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  border: 1px solid rgba(255, 255, 255, 0.5);
}

.header {
  text-align: center;
  margin-bottom: 40px;
  
  h2 {
    font-size: 28px;
    font-weight: 600;
    color: #1d1d1f;
    margin-bottom: 10px;
  }
  
  .subtitle {
    font-size: 17px;
    color: #86868b;
  }
}

.files-area {
  display: flex;
  gap: 20px;
  margin-bottom: 30px;
  
  @media (max-width: 600px) {
    flex-direction: column;
  }
}

.file-card {
  flex: 1;
  background: rgba(245, 245, 247, 0.6);
  border-radius: 12px;
  padding: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  transition: all 0.3s ease;
  border: 2px solid transparent;
  
  &.has-file {
    background: #fff;
    border-color: #e5e5ea;
    box-shadow: 0 4px 12px rgba(0,0,0,0.05);
  }
  
  .card-icon {
    margin-bottom: 16px;
  }
  
  .card-content {
    margin-bottom: 20px;
    min-height: 50px;
    
    .label {
      display: block;
      font-size: 13px;
      font-weight: 600;
      color: #86868b;
      margin-bottom: 4px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    
    .filename {
      font-size: 15px;
      color: #1d1d1f;
      word-break: break-all;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
    }
    
    .server-tag {
      margin-top: 4px;
    }
    
    .placeholder {
      font-size: 15px;
      color: #a1a1a6;
      font-style: italic;
    }
  }
}

.action-footer {
  text-align: center;
  margin-top: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.reset-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #ff9500;
  margin-bottom: 8px;
}

.confirm-btn {
  width: 200px;
  height: 44px;
  font-size: 16px;
  font-weight: 500;
}

.progress-section {
  margin-top: 40px;
  border-top: 1px solid #e5e5ea;
  padding-top: 30px;
}

.progress-item {
  margin-bottom: 20px;
  
  .progress-info {
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;
    font-size: 14px;
    color: #1d1d1f;
  }
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.5s ease;
}

.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
