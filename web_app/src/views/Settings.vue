<template>
  <div class="settings-page">
    <div class="settings-content">
      <h2>系统设置</h2>

      <el-card class="settings-card">
      <el-form ref="formRef" :model="form" label-width="120px" label-position="left">
        <el-divider content-position="left">
          <el-icon><Setting /></el-icon>
          LLM 配置
        </el-divider>

        <el-form-item label="模型名称" prop="llm_model">
          <el-select v-model="form.llm_model" placeholder="请选择模型" style="width: 100%">
            <el-option label="GPT-3.5 Turbo" value="gpt-3.5-turbo" />
            <el-option label="GPT-4" value="gpt-4" />
            <el-option label="GPT-4 Turbo" value="gpt-4-turbo" />
            <el-option label="GPT-4o" value="gpt-4o" />
            <el-option label="GPT-4o-mini" value="gpt-4o-mini" />
            <el-option label="Claude 3 Sonnet" value="claude-3-sonnet" />
            <el-option label="Claude 3 Opus" value="claude-3-opus" />
            <el-option label="Claude 3.5 Sonnet" value="claude-3.5-sonnet" />
            <el-option label="通义千问" value="qwen-turbo" />
            <el-option label="通义千问-Plus" value="qwen-plus" />
            <el-option label="通义千问-Max" value="qwen-max" />
            <el-option label="文心一言" value="ernie-bot" />
            <el-option label="DeepSeek" value="deepseek-chat" />
            <el-option label="DeepSeek-V3" value="deepseek-v3" />
            <el-option label="自定义模型" value="custom" />
          </el-select>
        </el-form-item>

        <!-- 自定义模型名称输入 -->
        <el-form-item v-if="form.llm_model === 'custom'" label="自定义模型" prop="custom_model_name">
          <el-input v-model="form.custom_model_name" placeholder="请输入自定义模型名称，如: gpt-4o-2024-08-06" clearable />
          <div class="form-tip">输入您想使用的任意模型名称</div>
        </el-form-item>

        <el-form-item label="API 地址" prop="llm_base_url">
          <el-input v-model="form.llm_base_url" placeholder="请输入 LLM API 基础 URL" clearable />
          <div class="form-tip">例如: https://api.openai.com/v1 或 https://dashscope.aliyuncs.com/compatible-mode/v1</div>
        </el-form-item>

        <el-form-item label="API 密钥" prop="llm_api_key">
          <el-input v-model="form.llm_api_key" type="password" placeholder="请输入 API 密钥" show-password clearable />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="testing" @click="handleTestConnection">
            <el-icon><Connection /></el-icon>
            测试连接
          </el-button>
        </el-form-item>

        <el-divider content-position="left">
          <el-icon><Setting /></el-icon>
          分析配置
        </el-divider>

        <el-form-item label="启用情感分析" prop="enable_sentiment">
          <el-switch v-model="form.enable_sentiment" active-text="启用" inactive-text="禁用" />
          <div class="form-tip">启用后将使用 LLM 对评论进行情感分析（好评/差评/中性）</div>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="saving" @click="handleSave">
            <el-icon><Check /></el-icon>
            保存设置
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="user-card">
      <template #header><span>用户信息</span></template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="用户名">{{ userStore.userInfo?.username }}</el-descriptions-item>
        <el-descriptions-item label="邮箱">{{ userStore.userInfo?.email || '未设置' }}</el-descriptions-item>
        <el-descriptions-item label="注册时间">{{ formatDate(userStore.userInfo?.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="用户ID">{{ userStore.userInfo?.id }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { Setting, Connection, Check } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { settingsApi } from '@/api/settings'

const userStore = useUserStore()
const formRef = ref()
const testing = ref(false)
const saving = ref(false)

const form = reactive({
  llm_model: 'gpt-3.5-turbo',
  custom_model_name: '',
  llm_base_url: 'https://api.openai.com/v1',
  llm_api_key: '',
  enable_sentiment: true
})

async function handleTestConnection() {
  testing.value = true
  try {
    await settingsApi.testLLM({
      llm_model: form.llm_model,
      custom_model_name: form.custom_model_name,
      llm_base_url: form.llm_base_url,
      llm_api_key: form.llm_api_key
    })
    ElMessage.success('连接测试成功')
  } catch (error) {
    const errorMsg = error.response?.data?.detail || '连接测试失败'
    ElMessage.error(errorMsg)
  } finally {
    testing.value = false
  }
}

async function handleSave() {
  saving.value = true
  try {
    console.log('[Frontend DEBUG] Saving form:', JSON.stringify(form, null, 2))
    await settingsApi.update(form)
    ElMessage.success('设置保存成功')
  } catch (error) {
    console.error('[Frontend DEBUG] Save error:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

function handleReset() {
  fetchSettings()
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

async function fetchSettings() {
  try {
    const data = await settingsApi.get()
    console.log('[Frontend DEBUG] Loaded settings:', JSON.stringify(data, null, 2))
    Object.assign(form, data)
    console.log('[Frontend DEBUG] Form after assign:', JSON.stringify(form, null, 2))
  } catch (error) {
    console.error('获取设置失败', error)
  }
}

onMounted(() => {
  fetchSettings()
})
</script>

<style scoped>
/* 高级渐变背景 */
.settings-page {
  padding: 20px;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #4facfe 75%, #00f2fe 100%);
  background-size: 400% 400%;
  animation: gradientShift 15s ease infinite;
  color: #1a1a1a;
}

/* 内容容器限制宽度但居中 */
.settings-content {
  max-width: 900px;
  margin: 0 auto;
}

@keyframes gradientShift {
  0% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}

.settings-page h2 {
  display: block;
  width: 100%;
  margin-bottom: 20px;
  color: #fff;
  font-weight: 700;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
  text-align: center;
}
.settings-card,
.user-card {
  margin-bottom: 20px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
}

/* 表单样式 */
:deep(.el-form-item__label) {
  color: #1a1a1a;
  font-weight: 500;
}
:deep(.el-input__wrapper),
:deep(.el-select .el-input__wrapper) {
  background: rgba(255, 255, 255, 0.8);
  border-radius: 12px;
  border: 1px solid rgba(0, 0, 0, 0.1);
}
:deep(.el-input__wrapper:hover),
:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.3);
}
:deep(.el-button--primary) {
  background: linear-gradient(135deg, #667eea, #764ba2);
  border: none;
  border-radius: 12px;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
  transition: all 0.3s ease;
  color: #fff;
}
:deep(.el-button--primary:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5);
}

/* 分割线 */
:deep(.el-divider__text) {
  background: transparent;
  font-weight: 600;
  color: #1a1a1a;
}

/* 描述列表 */
:deep(.el-descriptions) {
  background: rgba(255, 255, 255, 0.5);
  border-radius: 12px;
}
:deep(.el-descriptions__label) {
  background: rgba(102, 126, 234, 0.15) !important;
  font-weight: 500;
  color: #1a1a1a;
}
:deep(.el-descriptions__content) {
  color: #1a1a1a;
}

.form-tip {
  font-size: 12px;
  color: #4a5568;
  margin-top: 4px;
}
</style>
