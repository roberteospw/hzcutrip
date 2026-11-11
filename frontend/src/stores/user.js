import { defineStore } from 'pinia'
import api from '../api'

function cachedUser() {
  try {
    return JSON.parse(localStorage.getItem('tp_user') || 'null')
  } catch {
    return null
  }
}

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('tp_token') || '',
    user: cachedUser(),
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    isAdmin: (state) => state.user?.role === 'admin',
  },
  actions: {
    setAuth(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('tp_token', token)
      localStorage.setItem('tp_user', JSON.stringify(user))
    },
    async login(form) {
      const data = await api.post('/auth/login', form)
      this.setAuth(data.token, data.user)
      return data
    },
    async register(form) {
      return api.post('/auth/register', form)
    },
    async fetchMe() {
      const data = await api.get('/auth/me')
      this.user = data
      localStorage.setItem('tp_user', JSON.stringify(data))
      return data
    },
    async updateProfile(payload) {
      const data = await api.put('/auth/profile', payload)
      this.user = data
      localStorage.setItem('tp_user', JSON.stringify(data))
      return data
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('tp_token')
      localStorage.removeItem('tp_user')
    },
  },
})
