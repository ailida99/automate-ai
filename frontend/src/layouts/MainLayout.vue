<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand-block" @click="router.push('/chat')">
        <div class="brand-mark">
          <el-icon><Van /></el-icon>
        </div>
        <div>
          <div class="brand-name">AutoMate AI</div>
          <div class="brand-subtitle">智能汽车推荐 Agent</div>
        </div>
      </div>

      <el-menu :default-active="activePath" mode="horizontal" router class="top-nav">
        <el-menu-item index="/chat">
          <el-icon><ChatDotRound /></el-icon>
          <span>智能顾问</span>
        </el-menu-item>
        <el-menu-item index="/cars">
          <el-icon><Van /></el-icon>
          <span>选车中心</span>
        </el-menu-item>
        <el-menu-item index="/profile">
          <el-icon><User /></el-icon>
          <span>购车画像</span>
        </el-menu-item>
      </el-menu>

      <el-dropdown trigger="click" @command="handleCommand">
        <button class="user-trigger">
          <span class="avatar">{{ initial }}</span>
          <span class="user-name">{{ auth.user?.username || '用户' }}</span>
          <el-icon><ArrowDown /></el-icon>
        </button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item disabled>{{ auth.user?.email }}</el-dropdown-item>
            <el-dropdown-item command="profile">编辑购车画像</el-dropdown-item>
            <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </header>

    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const activePath = computed(() => route.path)
const initial = computed(() => (auth.user?.username || 'A').slice(0, 1).toUpperCase())

onMounted(() => {
  auth.bootstrap()
})

function handleCommand(command: string) {
  if (command === 'profile') {
    router.push('/profile')
    return
  }
  if (command === 'logout') {
    auth.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}
</script>