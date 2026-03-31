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
.el-aside { background-color: #001529; }
.logo { padding: 20px; text-align: center; color: #fff; }
.logo h2 { margin: 0; font-size: 20px; }
.el-header { background-color: #fff; border-bottom: 1px solid #e8e8e8; display: flex; align-items: center; }
.header-content { width: 100%; display: flex; justify-content: space-between; align-items: center; }
.title { font-size: 18px; font-weight: 500; }
.user-info { display: flex; align-items: center; gap: 16px; }
.el-main { background-color: #f0f2f5; }
</style>
