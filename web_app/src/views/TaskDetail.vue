<template>
  <div class="task-detail">
    <div class="page-header">
      <el-button link @click="$router.push('/')"><el-icon><ArrowLeft /></el-icon>返回</el-button>
      <h2>{{ task?.task_name || '任务详情' }}</h2>
    </div>

    <el-row :gutter="16" class="stats-row">
      <el-col :xs="12" :sm="6">
        <el-card class="stat-card total">
          <div class="stat-icon"><el-icon :size="32"><Document /></el-icon></div>
          <div class="stat-content">
            <div class="stat-value">{{ task?.total_count || 0 }}</div>
            <div class="stat-label">总评论数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card class="stat-card positive">
          <div class="stat-icon"><el-icon :size="32"><SuccessFilled /></el-icon></div>
          <div class="stat-content">
            <div class="stat-value">{{ task?.positive_count || 0 }}</div>
            <div class="stat-label">好评</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card class="stat-card negative">
          <div class="stat-icon"><el-icon :size="32"><CircleCloseFilled /></el-icon></div>
          <div class="stat-content">
            <div class="stat-value">{{ task?.negative_count || 0 }}</div>
            <div class="stat-label">差评</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card class="stat-card neutral">
          <div class="stat-icon"><el-icon :size="32"><RemoveFilled /></el-icon></div>
          <div class="stat-content">
            <div class="stat-value">{{ task?.neutral_count || 0 }}</div>
            <div class="stat-label">中性</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="cloud-row">
      <el-col :xs="24" :md="8">
        <el-card>
          <template #header><span>全部词云</span></template>
          <div class="word-cloud">
            <el-tag v-for="(word, index) in allKeywords" :key="index" :type="getTagType(index)" :size="getTagSize(word.count)" class="word-tag">
              {{ word.keyword }}
            </el-tag>
            <el-empty v-if="allKeywords.length === 0" description="暂无数据" :image-size="60" />
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="8">
        <el-card>
          <template #header><span>好评词云</span></template>
          <div class="word-cloud">
            <el-tag v-for="(word, index) in positiveKeywords" :key="index" type="success" :size="getTagSize(word.count)" class="word-tag">
              {{ word.keyword }}
            </el-tag>
            <el-empty v-if="positiveKeywords.length === 0" description="暂无数据" :image-size="60" />
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="8">
        <el-card>
          <template #header><span>差评词云</span></template>
          <div class="word-cloud">
            <el-tag v-for="(word, index) in negativeKeywords" :key="index" type="danger" :size="getTagSize(word.count)" class="word-tag">
              {{ word.keyword }}
            </el-tag>
            <el-empty v-if="negativeKeywords.length === 0" description="暂无数据" :image-size="60" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="keywords-table">
      <template #header>
        <div class="table-header">
          <span>Top 100 关键词</span>
          <el-radio-group v-model="keywordFilter" size="small" @change="fetchFilteredKeywords">
            <el-radio-button label="all">全部</el-radio-button>
            <el-radio-button label="positive">好评</el-radio-button>
            <el-radio-button label="negative">差评</el-radio-button>
          </el-radio-group>
        </div>
      </template>
      <el-table :data="filteredKeywords" stripe max-height="400">
        <el-table-column type="index" label="排名" width="80" />
        <el-table-column prop="keyword" label="关键词" />
        <el-table-column prop="count" label="出现次数" width="120" sortable />
      </el-table>
    </el-card>

    <el-card class="comments-table">
      <template #header><span>评论列表</span></template>
      <el-table :data="comments" stripe max-height="400">
        <el-table-column prop="comment_content" label="评论内容" min-width="200" show-overflow-tooltip />
        <el-table-column prop="keywords" label="关键词" width="180">
          <template #default="{ row }">
            <div v-if="row.keywords" class="keywords-cell">
              <el-tag v-for="keyword in row.keywords.split(',').slice(0, 5)" :key="keyword" size="small" type="info" style="margin: 2px;">
                {{ keyword }}
              </el-tag>
            </div>
            <span v-else class="no-keywords">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="sentiment" label="情感" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.sentiment === 'positive'" type="success" size="small">好评</el-tag>
            <el-tag v-else-if="row.sentiment === 'negative'" type="danger" size="small">差评</el-tag>
            <el-tag v-else type="info" size="small">中性</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="comment_nickname" label="用户" width="120" />
        <el-table-column prop="comment_like_count" label="点赞" width="80" />
      </el-table>
      <div class="pagination">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="totalComments"
          layout="total, prev, pager, next"
          @current-change="fetchComments"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, Document, SuccessFilled, CircleCloseFilled, RemoveFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { tasksApi } from '@/api/tasks'

const route = useRoute()
const taskId = route.params.id

const task = ref(null)
const allKeywords = ref([])
const positiveKeywords = ref([])
const negativeKeywords = ref([])
const comments = ref([])
const keywordFilter = ref('all')
const currentPage = ref(1)
const pageSize = ref(20)
const totalComments = ref(0)

const filteredKeywords = ref([])

function getTagType(index) {
  const types = ['', 'success', 'warning', 'danger', 'info']
  return types[index % types.length]
}

function getTagSize(count) {
  if (count >= 50) return 'large'
  if (count >= 20) return 'default'
  return 'small'
}

async function fetchTaskDetail() {
  try {
    task.value = await tasksApi.getDetail(taskId)
  } catch (error) {
    ElMessage.error('获取任务详情失败')
  }
}

async function fetchKeywords() {
  try {
    // 获取全部关键词
    const all = await tasksApi.getKeywords(taskId)
    const allWithCount = all.keywords.map(k => ({ keyword: k, count: 1, sentiment: 'neutral' }))
    allKeywords.value = allWithCount.slice(0, 50)

    // 获取好评关键词
    const pos = await tasksApi.getKeywords(taskId, 'positive')
    positiveKeywords.value = pos.keywords.map(k => ({ keyword: k, count: 1 }))

    // 获取差评关键词
    const neg = await tasksApi.getKeywords(taskId, 'negative')
    negativeKeywords.value = neg.keywords.map(k => ({ keyword: k, count: 1 }))

    fetchFilteredKeywords()
  } catch (error) {
    console.error('获取关键词失败', error)
  }
}

async function fetchFilteredKeywords() {
  try {
    const sentiment = keywordFilter.value === 'all' ? null : keywordFilter.value
    const data = await tasksApi.getKeywords(taskId, sentiment)
    filteredKeywords.value = data.keywords.map(k => ({ keyword: k, count: 1, sentiment: keywordFilter.value }))
  } catch (error) {
    console.error('获取关键词失败', error)
  }
}

async function fetchComments(page = 1) {
  try {
    const data = await tasksApi.getComments(taskId, page, pageSize.value)
    comments.value = data.items
    totalComments.value = data.total
  } catch (error) {
    console.error('获取评论失败', error)
  }
}

onMounted(() => {
  fetchTaskDetail()
  fetchKeywords()
  fetchComments()
})
</script>

<style scoped>
/* 高级渐变背景 */
.task-detail {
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

/* 页面标题 */
.page-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 20px;
}
.page-header h2 {
  margin: 0;
  color: #fff;
  font-weight: 700;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
}
.page-header :deep(.el-button) {
  color: #fff;
}

/* 统计卡片区域 */
.stats-row { margin-bottom: 16px; }
.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
  transition: all 0.3s ease;
  overflow: hidden;
  position: relative;
}
.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
}
.stat-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 12px 40px rgba(31, 38, 135, 0.25);
}

.stat-card.total::before {
  background: linear-gradient(90deg, #667eea, #764ba2);
}
.stat-card.positive::before {
  background: linear-gradient(90deg, #11998e, #38ef7d);
}
.stat-card.negative::before {
  background: linear-gradient(90deg, #eb3349, #f45c43);
}
.stat-card.neutral::before {
  background: linear-gradient(90deg, #bdc3c7, #2c3e50);
}

/* 统计图标 */
.stat-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: linear-gradient(135deg, rgba(255,255,255,0.3), rgba(255,255,255,0.1));
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
}
.stat-card.total .stat-icon {
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}
.stat-card.positive .stat-icon {
  background: linear-gradient(135deg, #11998e, #38ef7d);
  color: white;
  box-shadow: 0 4px 15px rgba(56, 239, 125, 0.4);
}
.stat-card.negative .stat-icon {
  background: linear-gradient(135deg, #eb3349, #f45c43);
  color: white;
  box-shadow: 0 4px 15px rgba(235, 51, 73, 0.4);
}
.stat-card.neutral .stat-icon {
  background: linear-gradient(135deg, #bdc3c7, #2c3e50);
  color: white;
  box-shadow: 0 4px 15px rgba(44, 62, 80, 0.4);
}

.stat-content { flex: 1; }
.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #1a1a1a;
}
.stat-label {
  color: #4a5568;
  font-size: 13px;
  font-weight: 500;
  letter-spacing: 0.5px;
}

/* 词云区域 */
.cloud-row { margin-bottom: 16px; }
.cloud-row :deep(.el-card) {
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.1);
}
.cloud-row :deep(.el-card__header) {
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
  font-weight: 600;
  color: #1a1a1a;
}

.word-cloud {
  min-height: 200px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-content: flex-start;
  justify-content: center;
  padding: 16px 0;
}
.word-tag {
  cursor: pointer;
  transition: all 0.3s ease;
  border-radius: 20px;
  padding: 6px 14px;
  font-weight: 500;
}
.word-tag:hover {
  transform: scale(1.15) translateY(-2px);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}

/* 关键词表格 */
.keywords-table, .comments-table { margin-bottom: 16px; }
.keywords-table :deep(.el-card),
.comments-table :deep(.el-card) {
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.1);
}
.keywords-table :deep(.el-card__header),
.comments-table :deep(.el-card__header) {
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}
.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.table-header span {
  font-weight: 600;
  color: #1a1a1a;
}

/* 表格样式优化 */
:deep(.el-table) {
  background: transparent !important;
  color: #1a1a1a;
}
:deep(.el-table__body tr) {
  background: rgba(255, 255, 255, 0.6) !important;
  color: #1a1a1a;
}
:deep(.el-table__body tr:hover > td) {
  background: rgba(102, 126, 234, 0.15) !important;
}
:deep(.el-table td) {
  color: #1a1a1a !important;
}
:deep(.el-table th) {
  background: rgba(102, 126, 234, 0.15) !important;
  color: #1a1a1a !important;
  font-weight: 600;
}

/* 分页 */
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}

/* 关键词单元格 */
.keywords-cell {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.no-keywords { color: #ccc; }

/* Tag 样式优化 */
:deep(.el-tag) {
  border-radius: 20px;
  padding: 4px 12px;
  font-weight: 500;
}
</style>
