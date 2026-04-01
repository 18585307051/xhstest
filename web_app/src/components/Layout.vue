<template>
  <el-container class="layout-container">
    <el-aside width="200px">
      <div class="logo">
        <h2>评论分析</h2>
      </div>
      <el-menu
        :default-active="$route.path"
        router
        background-color="#001529"
        text-color="#fff"
        active-text-color="#1890ff"
      >
        <el-menu-item index="/">
          <el-icon><Document /></el-icon>
          <span>任务管理</span>
        </el-menu-item>
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>
          <span>系统设置</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header>
        <div class="header-content">
          <span class="title">自媒体评论分析系统</span>
          <div class="user-info">
            <span>{{ userStore.userInfo?.username }}</span>
            <el-button type="primary" link @click="handleLogout">
              <el-icon><SwitchButton /></el-icon>
              登出
            </el-button>
          </div>
        </div>
      </el-header>

      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { useUserStore } from '@/stores/user'
import { useRouter } from 'vue-router'
import { Document, Setting, SwitchButton } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'

const userStore = useUserStore()
const router = useRouter()

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要登出吗？', '提示', { type: 'warning' })
    userStore.logout()
    router.push('/login')
  } catch {}
}
</script>

<style scoped>
.layout-container { height: 100vh; }

/* 侧边栏 - 高级渐变设计 */
.el-aside {
  background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
  position: relative;
  overflow: hidden;
}
.el-aside::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background:
    radial-gradient(circle at 20% 50%, rgba(102, 126, 234, 0.15) 0%, transparent 50%),
    radial-gradient(circle at 80% 80%, rgba(118, 75, 162, 0.15) 0%, transparent 50%);
  pointer-events: none;
}

/* Logo 区域 */
.logo {
  padding: 24px 20px;
  text-align: center;
  color: #fff;
  position: relative;
  z-index: 1;
}
.logo h2 {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea, #764ba2, #f093fb);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  letter-spacing: 2px;
}

/* 菜单样式 */
:deep(.el-menu) {
  background: transparent !important;
  border: none !important;
}
:deep(.el-menu-item) {
  color: rgba(255, 255, 255, 0.7) !important;
  margin: 4px 12px;
  border-radius: 12px;
  transition: all 0.3s ease;
}
:deep(.el-menu-item:hover) {
  background: rgba(102, 126, 234, 0.15) !important;
  color: #fff !important;
}
:deep(.el-menu-item.is-active) {
  background: linear-gradient(135deg, #667eea, #764ba2) !important;
  color: #fff !important;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}
:deep(.el-menu-item .el-icon) {
  color: inherit;
}

/* 头部 */
.el-header {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
  display: flex;
  align-items: center;
  box-shadow: 0 2px 20px rgba(0, 0, 0, 0.05);
}
.header-content {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}
.title {
  flex: 1;
  font-size: 18px;
  font-weight: 600;
  color: #1a1a1a;
  text-align: center;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-left: auto;
}
.user-info span {
  color: #1a1a1a;
  font-weight: 500;
}

/* 主内容区域 */
.el-main {
  background: transparent;
  padding: 0;
}
</style>
