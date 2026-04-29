import { defineStore } from 'pinia'
import { login, getProfile } from '@/api/user'

export const useUserStore = defineStore('user', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    token: localStorage.getItem('token') || ''
  }),
  
  getters: {
    isLoggedIn: (state) => !!state.token,
    userInfo: (state) => state.user
  },
  
  actions: {
    async loginAction(loginData) {
      const res = await login(loginData)
      this.token = res.data.token
      this.user = {
        id: res.data.user_id,
        username: res.data.username,
        avatar: res.data.avatar
      }
      localStorage.setItem('token', res.data.token)
      localStorage.setItem('user', JSON.stringify(this.user))
      return res
    },
    
    async getProfileAction() {
      const res = await getProfile()
      this.user = res.data
      localStorage.setItem('user', JSON.stringify(res.data))
      return res
    },
    
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
