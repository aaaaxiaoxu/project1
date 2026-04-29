<template>
  <div class="cart container">
    <div class="cart-content">
      <div class="cart-header">
        <el-checkbox v-model="allSelected" @change="handleSelectAll">全选</el-checkbox>
        <span class="header-item">商品信息</span>
        <span class="header-item">单价</span>
        <span class="header-item">数量</span>
        <span class="header-item">小计</span>
        <span class="header-item">操作</span>
      </div>
      
      <div v-if="cartItems.length > 0" class="cart-list">
        <div v-for="item in cartItems" :key="item.id" class="cart-item">
          <el-checkbox v-model="item.selected" @change="handleSelectChange(item)" />
          <div class="product-info" @click="goToProduct(item.product.id)">
            <img :src="item.product.main_image || '/placeholder.png'" class="product-image" />
            <div class="product-detail">
              <div class="product-title">{{ item.product.title }}</div>
              <div class="product-meta">{{ item.product.condition_display }}</div>
            </div>
          </div>
          <div class="price">{{ item.product.price }}</div>
          <div class="quantity">
            <el-input-number
              v-model="item.quantity"
              :min="1"
              :max="item.product.stock"
              size="small"
              @change="handleQuantityChange(item)"
            />
          </div>
          <div class="subtotal">{{ item.total_price }}</div>
          <div class="action">
            <el-button type="danger" link @click="handleDelete(item.id)">删除</el-button>
          </div>
        </div>
      </div>
      
      <el-empty v-else description="购物车是空的">
        <el-button type="primary" @click="$router.push({ name: 'Products' })">去逛逛</el-button>
      </el-empty>
      
      <div v-if="cartItems.length > 0" class="cart-footer">
        <div class="footer-left">
          <el-button link @click="handleClearCart">清空购物车</el-button>
        </div>
        <div class="footer-right">
          <span class="total-info">
            已选 <strong>{{ selectedCount }}</strong> 件商品，合计：
            <span class="total-price">¥{{ totalPrice }}</span>
          </span>
          <el-button type="primary" size="large" @click="handleCheckout" :disabled="selectedCount === 0">
            结算
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useCartStore } from '@/store/cart'
import { updateCartItem, deleteCartItem, selectAllCart, unselectAllCart, clearCart } from '@/api/cart'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const cartStore = useCartStore()

const cartItems = ref([])
const totalPrice = ref(0)
const selectedCount = ref(0)

const allSelected = computed({
  get: () => cartItems.value.length > 0 && cartItems.value.every(item => item.selected),
  set: () => {}
})

const fetchCart = async () => {
  await cartStore.getCartAction()
  cartItems.value = cartStore.cartItems
  totalPrice.value = cartStore.totalPrice
  selectedCount.value = cartStore.selectedCount
}

const handleSelectAll = async (val) => {
  if (val) {
    await selectAllCart()
  } else {
    await unselectAllCart()
  }
  await fetchCart()
}

const handleSelectChange = async (item) => {
  await updateCartItem(item.id, { selected: item.selected })
  await fetchCart()
}

const handleQuantityChange = async (item) => {
  await updateCartItem(item.id, { quantity: item.quantity })
  await fetchCart()
}

const handleDelete = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这个商品吗？', '提示', { type: 'warning' })
    await deleteCartItem(id)
    ElMessage.success('删除成功')
    await fetchCart()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败')
    }
  }
}

const handleClearCart = async () => {
  try {
    await ElMessageBox.confirm('确定要清空购物车吗？', '提示', { type: 'warning' })
    await clearCart()
    ElMessage.success('购物车已清空')
    await fetchCart()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('清空失败')
    }
  }
}

const handleCheckout = () => {
  const selectedItems = cartItems.value.filter(item => item.selected)
  if (selectedItems.length === 0) {
    ElMessage.warning('请选择要结算的商品')
    return
  }
  
  const sellerIds = [...new Set(selectedItems.map(item => item.product.seller?.id))]
  if (sellerIds.length > 1) {
    ElMessage.warning('购物车中包含不同卖家的商品，请分开结算')
    return
  }
  
  router.push({ name: 'Orders', query: { checkout: 'true' } })
}

const goToProduct = (id) => {
  router.push({ name: 'ProductDetail', params: { id } })
}

onMounted(() => {
  fetchCart()
})
</script>

<style lang="scss" scoped>
.cart {
  .cart-content {
    background: #fff;
    border-radius: 8px;
    padding: 20px;
    
    .cart-header {
      display: flex;
      align-items: center;
      padding: 15px 0;
      border-bottom: 1px solid #f0f0f0;
      font-weight: bold;
      
      .header-item {
        flex: 1;
        text-align: center;
        
        &:nth-child(2) {
          flex: 3;
          text-align: left;
        }
      }
    }
    
    .cart-list {
      .cart-item {
        display: flex;
        align-items: center;
        padding: 20px 0;
        border-bottom: 1px solid #f0f0f0;
        
        .product-info {
          flex: 3;
          display: flex;
          gap: 15px;
          cursor: pointer;
          
          .product-image {
            width: 80px;
            height: 80px;
            object-fit: cover;
            border-radius: 4px;
          }
          
          .product-detail {
            .product-title {
              margin-bottom: 8px;
              &:hover {
                color: #f5a623;
              }
            }
            
            .product-meta {
              font-size: 12px;
              color: #999;
            }
          }
        }
        
        .price, .quantity, .subtotal, .action {
          flex: 1;
          display: flex;
          justify-content: center;
          align-items: center;
        }
        
        .price {
          color: #f5a623;
          font-weight: bold;
          
          &::before {
            content: '¥';
          }
        }
        
        .subtotal {
          color: #f5a623;
          font-weight: bold;
          font-size: 16px;
          
          &::before {
            content: '¥';
          }
        }
      }
    }
    
    .cart-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 20px 0;
      
      .footer-right {
        display: flex;
        align-items: center;
        gap: 20px;
        
        .total-info {
          strong {
            color: #f5a623;
          }
          
          .total-price {
            color: #f5a623;
            font-size: 24px;
            font-weight: bold;
          }
        }
      }
    }
    
    :deep(.el-button--primary) {
      background-color: #f5a623;
      border-color: #f5a623;
      &:hover {
        background-color: #d4911f;
        border-color: #d4911f;
      }
    }
  }
}
</style>
