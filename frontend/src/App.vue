<template>
  <div class="app-layout">
    <!-- Sidebar Navigation -->
    <aside class="sidebar">
      <div class="brand">
        <div class="logo-icon">
          <el-icon><DataAnalysis /></el-icon>
        </div>
        <h1>Excel 对比专家</h1>
      </div>

      <nav class="nav-menu">
        <div 
          class="nav-item" 
          :class="{ active: currentView === 'import' }"
          @click="switchView('import')"
        >
          <el-icon><FolderOpened /></el-icon>
          <span>数据导入</span>
        </div>
        <div 
          class="nav-item" 
          :class="{ active: currentView === 'work' }"
          @click="switchView('work')"
        >
          <el-icon><EditPen /></el-icon>
          <span>对比工作台</span>
          <el-tag v-if="stats.remaining > 0" size="small" type="danger" effect="dark" round class="badge">{{ stats.remaining }}</el-tag>
        </div>
        <div 
          class="nav-item" 
          :class="{ active: currentView === 'results' }"
          @click="switchView('results')"
        >
          <el-icon><List /></el-icon>
          <span>结果列表</span>
          <el-tag v-if="stats.completed > 0" size="small" type="success" effect="plain" round class="badge">{{ stats.completed }}</el-tag>
        </div>
      </nav>

      <!-- Real-time History Widget -->
      <div class="history-widget" v-if="recentItems.length > 0">
        <div class="widget-title">最近处理</div>
        <div class="history-list">
          <div 
            v-for="item in recentItems" 
            :key="item.id" 
            class="history-item"
            @click="editHistoryItem(item.id)"
          >
            <div class="history-icon">
              <el-icon color="#34c759"><CircleCheckFilled /></el-icon>
            </div>
            <div class="history-info">
              <div class="code">{{ item.call_number }}</div>
              <div class="time">{{ formatTime(item.updated_at) }}</div>
            </div>
          </div>
        </div>
      </div>
    </aside>

    <!-- Main Content Area -->
    <main class="main-content">
      <transition name="fade-slide" mode="out-in">
        <component 
          :is="activeComponent" 
          :key="currentView"
          :edit-item-id="editingId"
          @load-complete="handleLoadComplete"
          @view-results="switchView('results')"
          @edit-item="handleEditItem"
          @cancel-edit="handleCancelEdit"
          @edit-saved="handleEditSaved"
          @back="switchView('work')"
        />
      </transition>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import FileLoader from './components/FileLoader.vue'
import CompareWorkstation from './components/CompareWorkstation.vue'
import ResultsView from './components/ResultsView.vue'

const currentView = ref('import') // 'import', 'work', 'results'
const editingId = ref(null)
const stats = ref({ total: 0, completed: 0, remaining: 0 })
const recentItems = ref([])

const activeComponent = computed(() => {
  switch (currentView.value) {
    case 'import': return FileLoader
    case 'work': return CompareWorkstation
    case 'results': return ResultsView
    default: return FileLoader
  }
})

// Check system status on load
const checkSystemStatus = async () => {
  try {
    // Check if files exist
    const { data: files } = await axios.get('/api/files-status')
    if (files.main && files.compare) {
      // Files loaded, go to work
      currentView.value = 'work'
      fetchStats()
    }
  } catch (e) {
    console.error("System check failed", e)
  }
}

const fetchStats = async () => {
  try {
    const { data } = await axios.get('/api/work-stats')
    stats.value = data
    
    // Also fetch recent history (we can reuse results endpoint with limit)
    const { data: history } = await axios.get('/api/results', { params: { page: 1, limit: 5 } })
    recentItems.value = history.items
  } catch (e) {
    console.error(e)
  }
}

const switchView = (view) => {
  currentView.value = view
  editingId.value = null // Clear edit mode when switching views manually
  if (view !== 'import') {
    fetchStats()
  }
}

const handleLoadComplete = () => {
  fetchStats()
  currentView.value = 'work'
}

const handleEditItem = (id) => {
  editingId.value = id
  currentView.value = 'work'
}

const handleCancelEdit = () => {
  editingId.value = null
  // If we were in 'work' view editing, maybe stay there or go back to results?
  // Usually go back to where we came from.
  // For simplicity, if we were editing, we probably came from results or history.
  // Let's go to results view if cancelled? Or just clear edit mode and show next item?
  // User might want to go back to results.
  currentView.value = 'results'
}

const handleEditSaved = () => {
  editingId.value = null
  ElMessage.success('修改已保存')
  fetchStats()
  // Stay in work view to continue next item? Or go back to results?
  // If editing history, usually go back to list.
  currentView.value = 'results'
}

const editHistoryItem = (id) => {
  handleEditItem(id)
}

const formatTime = (isoStr) => {
  if (!isoStr) return ''
  const date = new Date(isoStr)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

// Poll stats occasionally if in work mode
let pollTimer
watch(currentView, (newVal) => {
  if (newVal === 'work') {
    fetchStats()
    pollTimer = setInterval(fetchStats, 5000)
  } else {
    clearInterval(pollTimer)
  }
})

onMounted(() => {
  checkSystemStatus()
})
</script>

<style lang="scss">
:root {
  --sidebar-width: 260px;
  --primary-color: #007aff;
  --bg-color: #f5f5f7;
  --sidebar-bg: rgba(255, 255, 255, 0.8);
  --glass-border: 1px solid rgba(0, 0, 0, 0.05);
}

body {
  margin: 0;
  background-color: var(--bg-color);
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
  color: #1d1d1f;
  overflow: hidden; /* App handles scrolling */
}

.app-layout {
  display: flex;
  height: 100vh;
  width: 100vw;
}

/* Sidebar Styling */
.sidebar {
  width: var(--sidebar-width);
  background: var(--sidebar-bg);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-right: var(--glass-border);
  display: flex;
  flex-direction: column;
  padding: 20px;
  box-sizing: border-box;
  z-index: 100;
  
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 40px;
    padding: 0 10px;
    
    .logo-icon {
      width: 36px;
      height: 36px;
      background: linear-gradient(135deg, #007aff, #00c7be);
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      font-size: 20px;
      box-shadow: 0 4px 12px rgba(0, 122, 255, 0.3);
    }
    
    h1 {
      font-size: 18px;
      font-weight: 600;
      margin: 0;
      background: linear-gradient(to right, #1d1d1f, #424245);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
  }
  
  .nav-menu {
    display: flex;
    flex-direction: column;
    gap: 8px;
    flex: 1;
    
    .nav-item {
      display: flex;
      align-items: center;
      padding: 12px 16px;
      border-radius: 12px;
      cursor: pointer;
      transition: all 0.2s ease;
      color: #515154;
      font-weight: 500;
      font-size: 14px;
      
      .el-icon {
        font-size: 18px;
        margin-right: 12px;
      }
      
      .badge {
        margin-left: auto;
      }
      
      &:hover {
        background: rgba(0, 0, 0, 0.03);
        color: #1d1d1f;
      }
      
      &.active {
        background: white;
        color: var(--primary-color);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        font-weight: 600;
      }
    }
  }
  
  .history-widget {
    margin-top: auto;
    padding-top: 20px;
    border-top: var(--glass-border);
    
    .widget-title {
      font-size: 12px;
      text-transform: uppercase;
      color: #86868b;
      font-weight: 600;
      margin-bottom: 12px;
      padding-left: 10px;
    }
    
    .history-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
      
      .history-item {
        display: flex;
        align-items: center;
        padding: 10px;
        border-radius: 10px;
        cursor: pointer;
        transition: background 0.2s;
        
        &:hover {
          background: rgba(0, 0, 0, 0.03);
        }
        
        .history-icon {
          margin-right: 10px;
          display: flex;
          align-items: center;
        }
        
        .history-info {
          flex: 1;
          
          .code {
            font-size: 13px;
            font-weight: 500;
            color: #1d1d1f;
          }
          
          .time {
            font-size: 11px;
            color: #86868b;
          }
        }
      }
    }
  }
}

/* Main Content Styling */
.main-content {
  flex: 1;
  padding: 30px;
  overflow-y: auto;
  position: relative;
  
  /* Glass container for components */
  > div {
    max-width: 1200px;
    margin: 0 auto;
  }
}

/* Transitions */
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: all 0.3s ease;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateX(20px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}
</style>
