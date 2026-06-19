import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

interface UserInfo {
  id: string
  username: string
  email: string
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<UserInfo | null>(null)
  const isAuthenticated = computed(() => user.value !== null)

  // Restore from localStorage on init
  const savedUser = localStorage.getItem('auth-user')
  const savedToken = localStorage.getItem('auth-token')
  if (savedUser && savedToken) {
    try { user.value = JSON.parse(savedUser) } catch { /* ignore */ }
  }

  async function apiCall(path: string, body: Record<string, string>) {
    const res = await fetch(`http://localhost:8000${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Network error' }))
      throw new Error(err.detail || 'Request failed')
    }
    return res.json()
  }

  async function login(email: string, password: string): Promise<string | null> {
    try {
      const data = await apiCall('/api/auth/login', { email, password })
      user.value = data.user
      localStorage.setItem('auth-token', data.token)
      localStorage.setItem('auth-user', JSON.stringify(data.user))
      return null // no error
    } catch (e: any) {
      return e.message || '登录失败'
    }
  }

  async function register(username: string, email: string, password: string): Promise<string | null> {
    try {
      const data = await apiCall('/api/auth/register', { username, email, password })
      user.value = data.user
      localStorage.setItem('auth-token', data.token)
      localStorage.setItem('auth-user', JSON.stringify(data.user))
      return null
    } catch (e: any) {
      return e.message || '注册失败'
    }
  }

  function logout() {
    user.value = null
    localStorage.removeItem('auth-token')
    localStorage.removeItem('auth-user')
  }

  return { user, isAuthenticated, login, register, logout }
})
