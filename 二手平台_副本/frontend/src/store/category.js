import { defineStore } from 'pinia'
import { getCategoryTree } from '@/api/product'

export const useCategoryStore = defineStore('category', {
  state: () => ({
    categories: []
  }),
  
  actions: {
    async getCategoryTreeAction() {
      const res = await getCategoryTree()
      this.categories = res.data || []
      return res
    }
  }
})
