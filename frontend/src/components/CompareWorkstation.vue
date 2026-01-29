<template>
  <div class="workstation-container" v-loading="loading">
    <div class="header-bar" v-if="currentItem">
      <div class="call-number">
        <span class="label">当前索书号</span>
        <span class="value">{{ currentItem.call_number }}</span>
      </div>
      <div class="progress-info">
        任务编号 #{{ currentItem.work_item_id }}
        <el-tag v-if="isEditing" type="warning" size="small" effect="dark" style="margin-left: 8px">正在编辑历史记录</el-tag>
      </div>
    </div>

    <div class="main-content" v-if="currentItem" ref="mainContentArea">
      <!-- Candidate Selector (if multiple) -->
      <div v-if="currentItem.compare_candidates.length > 1" class="candidate-selector">
        <el-alert
          title="在对比表中发现多条匹配记录"
          type="warning"
          show-icon
          :closable="false"
        >
          <div class="selector-controls">
            <span>请选择用于对比的记录：</span>
            <el-select v-model="selectedCandidateIndex" placeholder="选择记录" @change="updateCompareData">
              <el-option
                v-for="(cand, index) in currentItem.compare_candidates"
                :key="cand.id"
                :label="`记录行号 #${cand.row_index} (ID: ${cand.id})`"
                :value="index"
              />
            </el-select>
          </div>
        </el-alert>
      </div>

      <div class="comparison-area">
        <!-- Common Fields -->
        <div class="section-title">匹配字段对比</div>
        <div class="field-row header-row">
          <div class="col-field">字段名</div>
          <div class="col-val-header">主表数据</div>
          <div class="col-val-header">对比表数据</div>
          <div class="col-custom-header">最终结果</div>
        </div>

        <div v-for="field in commonKeys" :key="field" class="field-row" v-show="!field.includes('索书号') && !field.includes('索書號')">
            <div class="col-field">{{ field }}</div>
            
            <!-- Main Value Option -->
            <div class="col-val main-col" @click="selectValue(field, mainData[field])" :class="{ selected: isSelected(field, mainData[field]) }">
            <div class="val-text">{{ mainData[field] || '(空)' }}</div>
            <div class="expand-icon" v-if="isOverflow(mainData[field])" @click.stop="openTextModal('主表数据', mainData[field])">
              <el-icon><ZoomIn /></el-icon>
            </div>
            <div class="selection-indicator" v-if="isSelected(field, mainData[field])">
              <el-icon><Check /></el-icon>
            </div>
          </div>

          <!-- Compare Value Option -->
          <div class="col-val compare-col" @click="selectValue(field, compareData[field])" :class="{ selected: isSelected(field, compareData[field]) }">
            <div class="val-text">{{ compareData[field] || '(空)' }}</div>
            <div class="expand-icon" v-if="isOverflow(compareData[field])" @click.stop="openTextModal('对比表数据', compareData[field])">
              <el-icon><ZoomIn /></el-icon>
            </div>
            <div class="selection-indicator" v-if="isSelected(field, compareData[field])">
              <el-icon><Check /></el-icon>
            </div>
          </div>

          <!-- Custom Input -->
          <div class="col-custom">
            <el-input 
              v-model="finalValues[field]" 
              placeholder="自定义值" 
              size="default"
              @focus="selectionSource[field] = 'custom'"
            />
          </div>
        </div>

        <!-- Main Only Fields -->
        <div v-if="mainOnlyKeys.length" class="section-separator"></div>
        <div v-if="mainOnlyKeys.length" class="section-title">主表特有字段</div>
        <div v-for="field in mainOnlyKeys" :key="field" class="field-row">
          <div class="col-field">{{ field }}</div>
          <div class="col-val main-col full-width">
            <div class="val-text">{{ mainData[field] }}</div>
            <div class="expand-icon" v-if="isOverflow(mainData[field])" @click.stop="openTextModal('主表数据', mainData[field])">
              <el-icon><ZoomIn /></el-icon>
            </div>
          </div>
          <div class="col-custom">
             <el-input v-model="finalValues[field]" size="default" />
          </div>
        </div>

        <!-- Compare Only Fields -->
        <div v-if="compareOnlyKeys.length" class="section-separator"></div>
        <div v-if="compareOnlyKeys.length" class="section-title">对比表特有字段</div>
        <div v-for="field in compareOnlyKeys" :key="field" class="field-row">
          <div class="col-field">{{ field }}</div>
          <div class="col-val compare-col full-width">
            <div class="val-text">{{ compareData[field] }}</div>
            <div class="expand-icon" v-if="isOverflow(compareData[field])" @click.stop="openTextModal('对比表数据', compareData[field])">
              <el-icon><ZoomIn /></el-icon>
            </div>
          </div>
          <div class="col-custom">
             <el-input v-model="finalValues[field]" size="default" />
          </div>
        </div>

      </div>
    </div>
    
    <div v-else-if="!loading && allDone" class="empty-state">
      <el-result icon="success" title="全部完成" sub-title="所有记录都已处理完毕。">
        <template #extra>
          <el-button type="primary" @click="$emit('view-results')">查看结果</el-button>
        </template>
      </el-result>
    </div>

    <div class="footer-actions" v-if="currentItem">
      <el-button v-if="isEditing" @click="$emit('cancel-edit')">取消</el-button>
      
      <el-button type="primary" size="large" @click="saveAndNext" :loading="saving">
        {{ isEditing ? '保存修改' : '保存并处理下一条' }}
      </el-button>
    </div>

    <!-- Text View Modal -->
    <el-dialog
      v-model="textModalVisible"
      :title="textModalTitle"
      width="50%"
      align-center
    >
      <div class="full-text-content">
        {{ textModalContent }}
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="textModalVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const props = defineProps({
  editItemId: {
    type: Number,
    default: null
  }
})

const emit = defineEmits(['view-results', 'cancel-edit', 'edit-saved'])

const loading = ref(true)
const saving = ref(false)
const allDone = ref(false)
const currentItem = ref(null)
const selectedCandidateIndex = ref(0)
const mainContentArea = ref(null)

// Modal state
const textModalVisible = ref(false)
const textModalTitle = ref('')
const textModalContent = ref('')

const isEditing = computed(() => !!props.editItemId)

// Data containers
const mainData = ref({})
const compareData = ref({})

// Keys lists
const commonKeys = ref([])
const mainOnlyKeys = ref([])
const compareOnlyKeys = ref([])

// Selection State
const selectionSource = ref({})
const finalValues = ref({})

const fetchItem = async () => {
  loading.value = true
  try {
    let url = '/api/work-item/next'
    if (props.editItemId) {
      url = `/api/work-item/${props.editItemId}`
    }
    
    const { data } = await axios.get(url)
    
    if (data.status === 'all_done') {
      allDone.value = true
      currentItem.value = null
    } else {
      currentItem.value = data
      selectedCandidateIndex.value = 0
      initializeData()
      
      if (props.editItemId && data.result_data) {
        finalValues.value = { ...data.result_data }
      }
      
      // Scroll to top
      scrollToTop()
    }
  } catch (error) {
    ElMessage.error('获取任务数据失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

const initializeData = () => {
  if (!currentItem.value) return

  mainData.value = currentItem.value.main_data
  updateCompareData()
}

const updateCompareData = () => {
  const candidates = currentItem.value.compare_candidates
  if (candidates && candidates.length > 0) {
    compareData.value = candidates[selectedCandidateIndex.value].data
  } else {
    compareData.value = {}
  }
  
  computeKeys()
  if (!props.editItemId) {
      initializeSelections()
  } else {
      if (!currentItem.value.result_data) initializeSelections()
  }
}

const computeKeys = () => {
  const mKeys = Object.keys(mainData.value).filter(k => !k.startsWith('col_'))
  const cKeys = Object.keys(compareData.value)
  
  const common = mKeys.filter(k => cKeys.includes(k))
  const mOnly = mKeys.filter(k => !cKeys.includes(k))
  const cOnly = cKeys.filter(k => !mKeys.includes(k))
  
  commonKeys.value = common
  mainOnlyKeys.value = mOnly
  compareOnlyKeys.value = cOnly
}

const initializeSelections = () => {
  const selSource = {}
  const finals = {}

  commonKeys.value.forEach(k => {
    if (mainData.value[k]) {
      selSource[k] = 'main'
      finals[k] = mainData.value[k]
    } else if (compareData.value[k]) {
      selSource[k] = 'compare'
      finals[k] = compareData.value[k]
    } else {
      selSource[k] = 'custom'
      finals[k] = ''
    }
  })

  mainOnlyKeys.value.forEach(k => {
    finals[k] = mainData.value[k]
  })
  
  compareOnlyKeys.value.forEach(k => {
    finals[k] = compareData.value[k]
  })

  selectionSource.value = selSource
  finalValues.value = finals
}

watch(selectionSource, (newVal) => {
  for (const k of commonKeys.value) {
    if (newVal[k] === 'main') finalValues.value[k] = mainData.value[k]
    if (newVal[k] === 'compare') finalValues.value[k] = compareData.value[k]
  }
}, { deep: true })

const selectValue = (field, value) => {
  if (value === mainData.value[field]) {
    selectionSource.value[field] = 'main'
    finalValues.value[field] = value
  } else if (value === compareData.value[field]) {
    selectionSource.value[field] = 'compare'
    finalValues.value[field] = value
  }
}

const isSelected = (field, value) => {
  return finalValues.value[field] === value
}

const isOverflow = (text) => {
  return text && text.length > 50 // Simple length check approximation
}

const openTextModal = (title, content) => {
  textModalTitle.value = title
  textModalContent.value = content
  textModalVisible.value = true
}

const scrollToTop = () => {
  nextTick(() => {
    // Scroll the main content container instead of window
    const scrollContainer = document.querySelector('.main-content')
    if (scrollContainer) {
      scrollContainer.scrollTo({ top: 0, behavior: 'smooth' })
    } else {
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
  })
}

const saveAndNext = async () => {
  if (!currentItem.value) return
  saving.value = true
  
  try {
    await axios.post(`/api/work-item/${currentItem.value.work_item_id}/save`, finalValues.value)
    ElMessage.success('保存成功')
    
    if (isEditing.value) {
      emit('edit-saved')
    } else {
      fetchItem() // Load next, this also calls scrollToTop
    }
  } catch (error) {
    ElMessage.error('保存失败')
    console.error(error)
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchItem()
})

watch(() => props.editItemId, () => {
  fetchItem()
})
</script>

<style scoped lang="scss">
.workstation-container {
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  /* min-height removed to allow growth */
  border-radius: 24px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.05);
  display: flex;
  flex-direction: column;
  border: 1px solid rgba(255, 255, 255, 0.5);
  /* overflow: hidden removed to allow page scroll */
}

.header-bar {
  padding: 24px 32px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(255, 255, 255, 0.5);
  /* flex-shrink: 0 removed */
  
  .call-number {
    .label {
      font-size: 11px;
      color: #86868b;
      text-transform: uppercase;
      letter-spacing: 1px;
      display: block;
      margin-bottom: 6px;
      font-weight: 600;
    }
    .value {
      font-size: 28px;
      font-weight: 700;
      color: #1d1d1f;
      letter-spacing: -0.5px;
    }
  }
  
  .progress-info {
    color: #86868b;
    font-size: 13px;
    font-weight: 500;
    background: rgba(0, 0, 0, 0.03);
    padding: 6px 12px;
    border-radius: 20px;
  }
}

.main-content {
  flex: 1;
  padding: 32px;
  /* overflow-y: auto removed to allow page scroll */
}

.candidate-selector {
  margin-bottom: 24px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  margin: 30px 0 16px;
  color: #1d1d1f;
  display: flex;
  align-items: center;
  
  &::before {
    content: '';
    display: block;
    width: 4px;
    height: 16px;
    background: #007aff;
    border-radius: 2px;
    margin-right: 8px;
  }
}

.section-separator {
  height: 30px;
  border-bottom: 1px dashed rgba(0, 0, 0, 0.1);
  margin-bottom: 30px;
}

.field-row {
  display: grid;
  grid-template-columns: 140px 1fr 1fr 200px;
  gap: 16px;
  padding: 12px 16px; 
  border-radius: 12px;
  transition: all 0.2s;
  margin-bottom: 8px;
  border: 1px solid transparent;
  align-items: stretch;
  
  &:hover {
    background: rgba(255, 255, 255, 0.6);
    border-color: rgba(0, 0, 0, 0.05);
  }
  
  &.header-row {
    font-weight: 600;
    color: #86868b;
    background: #f5f5f7;
    padding: 12px 16px;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    border: none;
    margin-bottom: 12px;
    align-items: center;
    
    &:hover { background: #f5f5f7; border-color: transparent; }
  }
  
  .col-field {
    font-weight: 600;
    color: #424245;
    font-size: 13px;
    display: flex;
    align-items: center;
  }
  
  .col-val-header, .col-custom-header {
    font-weight: 600;
  }
  
  .col-val {
    padding: 12px 16px;
    border-radius: 8px;
    background: #fff;
    border: 2px solid rgba(0, 0, 0, 0.05);
    cursor: pointer;
    transition: all 0.2s cubic-bezier(0.25, 0.8, 0.25, 1);
    display: flex;
    align-items: center;
    position: relative;
    overflow: hidden;
    height: 50px;
    
    &:hover {
      border-color: #007aff;
      background: #f8faff;
    }
    
    &.selected {
      background: #f0f7ff;
      border-color: #007aff;
      box-shadow: 0 4px 12px rgba(0, 122, 255, 0.15);
    }
    
    .val-text {
      font-size: 14px;
      line-height: 1.4;
      color: #1d1d1f;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      width: 100%;
      padding-right: 24px; /* Space for icon */
    }
    
    .expand-icon {
      position: absolute;
      bottom: 4px;
      right: 4px;
      padding: 4px;
      color: #86868b;
      font-size: 16px;
      z-index: 5;
      
      &:hover {
        color: #007aff;
        background: rgba(0, 0, 0, 0.05);
        border-radius: 4px;
      }
    }
    
    .selection-indicator {
      position: absolute;
      top: 4px;
      right: 4px;
      width: 20px;
      height: 20px;
      background: #007aff;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      font-size: 12px;
    }
    
    &.full-width {
      background: #f9f9f9;
      cursor: default;
      border-color: transparent;
      &:hover { background: #f9f9f9; border-color: transparent; }
    }
  }
  
  .col-custom {
    display: flex;
    align-items: center;
  }
}

.footer-actions {
  padding: 24px 32px;
  border-top: 1px solid rgba(0, 0, 0, 0.05);
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(10px);
  display: flex;
  justify-content: flex-end;
  gap: 16px;
  position: sticky;
  bottom: 0;
  z-index: 10;
  /* flex-shrink removed */
}

.full-text-content {
  white-space: pre-wrap;
  line-height: 1.6;
  font-size: 15px;
  max-height: 60vh;
  overflow-y: auto;
  padding: 10px;
}

.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  flex: 1;
  padding: 60px;
}
</style>
