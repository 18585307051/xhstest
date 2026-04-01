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
        <el-card class="task-card" shadow="hover">
          <div class="task-status" :class="`status-${task.status}`">{{ statusMap[task.status] }}</div>
          <div class="task-card-content" @click="goToDetail(task.id)">
            <h3 class="task-name" :title="task.task_name">{{ task.task_name }}</h3>
            <p class="task-session">会话ID: {{ task.search_session_id }}</p>
            <div class="task-stats">
              <div class="stat-item"><span class="stat-label">总数</span><span class="stat-value">{{ task.total_count }}</span></div>
              <div class="stat-item positive"><span class="stat-label">好评</span><span class="stat-value">{{ task.positive_count }}</span></div>
              <div class="stat-item negative"><span class="stat-label">差评</span><span class="stat-value">{{ task.negative_count }}</span></div>
              <div class="stat-item neutral"><span class="stat-label">中性</span><span class="stat-value">{{ task.neutral_count }}</span></div>
            </div>
            <div class="task-time">{{ formatDate(task.created_at) }}</div>
          </div>
          <div class="task-actions">
            <el-button type="danger" size="small" :icon="Delete" @click.stop="handleDelete(task)" :loading="task.deleting">
              删除
            </el-button>
          </div>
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
import { Plus, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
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

async function handleDelete(task) {
  try {
    await ElMessageBox.confirm(
      `确定要删除任务"${task.task_name}"吗？此操作不可恢复。`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger'
      }
    )

    task.deleting = true
    await client.delete(`/tasks/${task.id}`)
    ElMessage.success('任务已删除')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '删除失败')
    }
  } finally {
    task.deleting = false
  }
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
/* 高级渐变背景 */
.tasks-page {
  padding: 20px;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #4facfe 75%, #00f2fe 100%);
  background-size: 400% 400%;
  animation: gradientShift 15s ease infinite;
  color: #1a1a1a;
}

@keyframes gradientShift {
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}
.page-header h2 {
  margin: 0;
  color: #fff;
  font-weight: 700;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
}
.page-header :deep(.el-button) {
  background: linear-gradient(135deg, #667eea, #764ba2);
  border: none;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
  color: #fff;
}

.task-card {
  margin-bottom: 16px;
  transition: all 0.3s ease;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
}
.task-card:hover {
  transform: translateY(-8px) scale(1.02);
  box-shadow: 0 15px 45px rgba(31, 38, 135, 0.25);
}

.task-card-content {
  cursor: pointer;
}

.task-actions {
  display: flex;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(0, 0, 0, 0.08);
}
.task-actions .el-button {
  flex: 1;
  border-radius: 12px;
}

.task-status {
  position: absolute;
  top: 10px;
  right: 10px;
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
  backdrop-filter: blur(10px);
}
.status-pending {
  background: linear-gradient(135deg, #bdc3c7, #95a5a6);
  color: white;
}
.status-processing {
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  animation: pulse 2s ease-in-out infinite;
}
.status-completed {
  background: linear-gradient(135deg, #11998e, #38ef7d);
  color: white;
}
.status-failed {
  background: linear-gradient(135deg, #eb3349, #f45c43);
  color: white;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.8; }
}

.task-name {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 8px 0;
  color: #1a1a1a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.task-session {
  color: #4a5568;
  font-size: 12px;
  margin: 0 0 12px 0;
}
.task-stats {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  padding: 12px 0;
  border-top: 1px solid rgba(0, 0, 0, 0.08);
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}
.stat-item { text-align: center; flex: 1; }
.stat-label {
  display: block;
  font-size: 11px;
  color: #4a5568;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 1px;
}
.stat-value {
  display: block;
  font-size: 22px;
  font-weight: 700;
  color: #1a1a1a;
}
.stat-item.positive .stat-value {
  color: #11998e;
}
.stat-item.negative .stat-value {
  color: #eb3349;
}
.stat-item.neutral .stat-value {
  color: #2c3e50;
}
.task-time { color: #718096; font-size: 12px; }
:deep(.el-card__body) { position: relative; }
</style>
