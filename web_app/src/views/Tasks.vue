<template>
  <div class="tasks-page">
    <div class="page-header">
      <h2>任务管理</h2>
      <el-button type="primary" @click="showUploadDialog = true">
        <el-icon><Plus /></el-icon>
        上传文件创建任务
      </el-button>
    </div>

    <el-row :gutter="16">
      <el-col v-for="task in tasks" :key="task.id" :xs="24" :sm="12" :md="8" :lg="6">
        <el-card class="task-card" shadow="hover" @click="goToDetail(task.id)">
          <div class="task-status" :class="`status-${task.status}`">{{ statusMap[task.status] }}</div>
          <h3 class="task-name" :title="task.task_name">{{ task.task_name }}</h3>
          <p class="task-session">会话ID: {{ task.search_session_id }}</p>
          <div class="task-stats">
            <div class="stat-item"><span class="stat-label">总数</span><span class="stat-value">{{ task.total_count }}</span></div>
            <div class="stat-item positive"><span class="stat-label">好评</span><span class="stat-value">{{ task.positive_count }}</span></div>
            <div class="stat-item negative"><span class="stat-label">差评</span><span class="stat-value">{{ task.negative_count }}</span></div>
            <div class="stat-item neutral"><span class="stat-label">中性</span><span class="stat-value">{{ task.neutral_count }}</span></div>
          </div>
          <div class="task-time">{{ formatDate(task.created_at) }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="!loading && tasks.length === 0" description="暂无任务，请上传文件创建任务" />

    <el-dialog v-model="showUploadDialog" title="上传文件创建任务" width="500px">
      <el-alert
        title="系统会自动从文件中提取搜索关键词和会话ID"
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      />
      <el-form label-width="80px">
        <el-form-item label="选择文件">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".csv,.json"
            :on-change="handleFileChange"
            :on-remove="handleFileRemove"
          >
            <el-button type="primary">点击选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">
                支持 CSV 或 JSON 格式<br>
                文件需包含 note_source_keyword 和 search_session_id 字段
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showUploadDialog = false">取消</el-button>
        <el-button type="primary" :loading="uploading" :disabled="!uploadForm.file" @click="handleUpload">
          上传并分析
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import client from '@/api/client'

const router = useRouter()
const showUploadDialog = ref(false)
const uploading = ref(false)
const loading = ref(false)
const uploadRef = ref()
const tasks = ref([])

const statusMap = {
  pending: '待处理',
  processing: '分析中',
  completed: '已完成',
  failed: '失败'
}

const uploadForm = ref({
  file: null
})

function handleFileChange(file) {
  uploadForm.value.file = file.raw
}

function handleFileRemove() {
  uploadForm.value.file = null
}

async function handleUpload() {
  if (!uploadForm.value.file) {
    ElMessage.warning('请选择文件')
    return
  }

  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', uploadForm.value.file)

    await client.post('/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })

    ElMessage.success('文件上传成功，任务正在分析中')
    showUploadDialog.value = false
    uploadForm.value.file = null
    if (uploadRef.value) {
      uploadRef.value.clearFiles()
    }
    fetchTasks()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '上传失败')
  } finally {
    uploading.value = false
  }
}

function goToDetail(taskId) {
  router.push(`/tasks/${taskId}`)
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

async function fetchTasks() {
  loading.value = true
  try {
    tasks.value = await client.get('/tasks')
  } catch (error) {
    console.error('获取任务列表失败', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchTasks()
})
</script>

<style scoped>
.tasks-page { padding: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-header h2 { margin: 0; }
.task-card { margin-bottom: 16px; cursor: pointer; transition: transform 0.2s; }
.task-card:hover { transform: translateY(-2px); }
.task-status { position: absolute; top: 10px; right: 10px; padding: 4px 8px; border-radius: 4px; font-size: 12px; }
.status-pending { background-color: #f0f0f0; color: #606266; }
.status-processing { background-color: #e6f7ff; color: #1890ff; }
.status-completed { background-color: #f6ffed; color: #52c41a; }
.status-failed { background-color: #fff1f0; color: #ff4d4f; }
.task-name { font-size: 16px; margin: 0 0 8px 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.task-session { color: #909399; font-size: 12px; margin: 0 0 12px 0; }
.task-stats { display: flex; justify-content: space-between; margin-bottom: 12px; padding: 8px 0; border-top: 1px solid #f0f0f0; border-bottom: 1px solid #f0f0f0; }
.stat-item { text-align: center; flex: 1; }
.stat-label { display: block; font-size: 12px; color: #909399; }
.stat-value { display: block; font-size: 18px; font-weight: 500; }
.stat-item.positive .stat-value { color: #67c23a; }
.stat-item.negative .stat-value { color: #f56c6c; }
.stat-item.neutral .stat-value { color: #909399; }
.task-time { color: #909399; font-size: 12px; }
:deep(.el-card__body) { position: relative; }
</style>
