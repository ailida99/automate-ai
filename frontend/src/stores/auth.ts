import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api, apiErrorMessage } from '../api/client'
import type { ApiResponse, LoginResult, User } from '../api/types'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('automate_token') || '')
  const user = ref<User | null>(null)
  const bootstrapping = ref(false)

  const isAuthenticated = computed(() => Boolean(token.value))

  function saveToken(value: string) {
    token.value = value
    localStorage.setItem('automate_token', value)
  }

  function clearAuth() {
    token.value = ''
    user.value = null
    localStorage.removeItem('automate_token')
    localStorage.removeItem('automate_session')
  }

  async function login(username: string, password: string) {
    const response = await api.post<ApiResponse<LoginResult>>('/auth/login', { username, password })
    saveToken(response.data.data.access_token)
    user.value = response.data.data.user
    return response.data.data
  }

  async function register(username: string, email: string, password: string) {
    const response = await api.post<ApiResponse<User>>('/auth/register', {
      username,
      email,
      password,
    })
    return response.data.data
  }

  async function bootstrap() {
    if (!token.value || user.value || bootstrapping.value) return
    bootstrapping.value = true
    try {
      const response = await api.get<ApiResponse<User>>('/users/me')
      user.value = response.data.data
    } catch (error) {
      console.warn(apiErrorMessage(error))
      clearAuth()
    } finally {
      bootstrapping.value = false
    }
  }

  function logout() {
    clearAuth()
  }

  return {
    token,
    user,
    bootstrapping,
    isAuthenticated,
    login,
    register,
    bootstrap,
    logout,
  }
})