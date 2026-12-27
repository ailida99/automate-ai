<template>
  <div class="login-page">
    <div class="login-visual">
      <div class="visual-glow visual-glow-a" />
      <div class="visual-glow visual-glow-b" />
      <div class="visual-content">
        <div class="brand-inline">
          <div class="brand-mark large"><el-icon><Van /></el-icon></div>
          <span>AutoMate AI</span>
        </div>
        <h1>找到真正适合你的<br /><span>下一辆车。</span></h1>
        <p>
          用一句自然语言描述预算、用车场景和偏好，Agent 会调用车企数据库、推荐算法与汽车知识库，给出可解释的选车建议。
        </p>
        <div class="visual-stats">
          <div><strong>6</strong><span>业务工具</span></div>
          <div><strong>30%</strong><span>预算权重</span></div>
          <div><strong>RAG</strong><span>知识增强</span></div>
        </div>
        <div class="visual-car">
          <span class="car-line" />
          <el-icon><Van /></el-icon>
          <span class="car-road" />
        </div>
      </div>
    </div>

    <div class="login-panel">
      <div class="login-card">
        <div class="login-heading">
          <span class="eyebrow">WELCOME BACK</span>
          <h2>{{ mode === 'login' ? '登录 AutoMate' : '创建你的账号' }}</h2>
          <p>{{ mode === 'login' ? '继续你的智能选车旅程。' : '保存购车画像，让推荐更懂你。' }}</p>
        </div>

        <el-tabs v-model="mode" class="auth-tabs">
          <el-tab-pane label="登录" name="login" />
          <el-tab-pane label="注册" name="register" />
        </el-tabs>

        <el-form
          v-if="mode === 'login'"
          ref="loginRef"
          :model="loginForm"
          :rules="loginRules"
          label-position="top"
          @submit.prevent="submitLogin"
        >
          <el-form-item label="用户名" prop="username">
            <el-input v-model="loginForm.username" size="large" placeholder="请输入用户名" :prefix-icon="User" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="loginForm.password"
              size="large"
              type="password"
              show-password
              placeholder="请输入密码"
              :prefix-icon="Lock"
              @keyup.enter="submitLogin"
            />
          </el-form-item>
          <el-button type="primary" size="large" class="submit-button" :loading="loading" @click="submitLogin">
            进入智能选车
          </el-button>
        </el-form>

        <el-form
          v-else
          ref="registerRef"
          :model="registerForm"
          :rules="registerRules"
          label-position="top"
          @submit.prevent="submitRegister"
        >
          <el-form-item label="用户名" prop="username">
            <el-input v-model="registerForm.username" size="large" placeholder="3～50 个字符" :prefix-icon="User" />
          </el-form-item>
          <el-form-item label="邮箱" prop="email">
            <el-input v-model="registerForm.email" size="large" placeholder="you@example.com" :prefix-icon="Message" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="registerForm.password"
              size="large"
              type="password"
              show-password
              placeholder="至少 8 个字符"
              :prefix-icon="Lock"
              @keyup.enter="submitRegister"
            />
          </el-form-item>
          <el-button type="primary" size="large" class="submit-button" :loading="loading" @click="submitRegister">
            创建账号
          </el-button>
        </el-form>

        <div class="demo-hint">
          <span>演示账号</span>
          <button type="button" @click="useDemo">demo / Demo@123456</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { Lock, Message, User } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { apiErrorMessage } from '../api/client'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const mode = ref<'login' | 'register'>('login')
const loading = ref(false)
const loginRef = ref<FormInstance>()
const registerRef = ref<FormInstance>()

const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({ username: '', email: '', password: '' })

const loginRules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const registerRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度为 3～50 个字符', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码至少 8 个字符', trigger: 'blur' },
  ],
}

function useDemo() {
  mode.value = 'login'
  loginForm.username = 'demo'
  loginForm.password = 'Demo@123456'
}

async function submitLogin() {
  if (loading.value) return
  const valid = await loginRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await auth.login(loginForm.username, loginForm.password)
    ElMessage.success('登录成功')
    router.push('/chat')
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  } finally {
    loading.value = false
  }
}

async function submitRegister() {
  if (loading.value) return
  const valid = await registerRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await auth.register(registerForm.username, registerForm.email, registerForm.password)
    ElMessage.success('注册成功，请登录')
    loginForm.username = registerForm.username
    loginForm.password = ''
    mode.value = 'login'
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  } finally {
    loading.value = false
  }
}
</script>
