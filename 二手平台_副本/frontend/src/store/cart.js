import { defineStore } from 'pinia'
import { getCart, addToCart, updateCartItem, deleteCartItem, selectAllCart, unselectAllCart } from '@/api/cart'

export const useCartStore = defineStore('cart', {
  state: () => ({
    cartItems: [],
    totalPrice: 0,
    totalCount: 0
  }),
  
  getters: {
    selectedItems: (state) => state.cartItems.filter(item => item.selected),
    selectedCount: (state) => state.cartItems.filter(item => item.selected).length
  },
  
  actions: {
    async getCartAction() {
      const res = await getCart()
      this.cartItems = res.data.items || []
      this.totalPrice = parseFloat(res.data.total_price) || 0
      this.totalCount = res.data.total_count || 0
      return res
    },
    
    async addToCartAction(data) {
      const res = await addToCart(data)
      await this.getCartAction()
      return res
    },
    
    async updateCartAction(id, data) {
      const res = await updateCartItem(id, data)
      await this.getCartAction()
      return res
    },
    
    async deleteCartAction(id) {
      const res = await deleteCartItem(id)
      await this.getCartAction()
      return res
    },
    
    async selectAllAction() {
      const res = await selectAllCart()
      await this.getCartAction()
      return res
    },
    
    async unselectAllAction() {
      const res = await unselectAllCart()
      await this.getCartAction()
      return res
    }
  }
})
