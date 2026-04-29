<template>
  <div class="order-detail container" v-loading="loading">
    <div v-if="order" class="detail-content">
      <div class="order-status-card">
        <div class="status-icon">
          <el-icon :size="48">
            <Clock v-if="order.status === 'pending'" />
            <Wallet v-if="order.status === 'paid'" />
            <Van v-if="order.status === 'shipped'" />
            <CircleCheck v-if="order.status === 'completed'" />
            <CircleClose v-if="order.status === 'cancelled'" />
          </el-icon>
        </div>
        <div class="status-text">
          <h2>{{ order.status_display }}</h2>
          <p v-if="order.status === 'pending'">请在24小时内完成支付</p>
          <p v-if="order.status === 'paid'">等待卖家发货</p>
          <p v-if="order.status === 'shipped'">商品正在配送中</p>
          <p v-if="order.status === 'completed'">交易已完成</p>
        </div>
      </div>
      
      <div class="order-info-card">
        <h3>订单信息</h3>
        <div class="info-row">
          <span class="label">订单编号</span>
          <span>{{ order.order_no }}</span>
        </div>
        <div class="info-row">
          <span class="label">创建时间</span>
          <span>{{ order.created_at }}</span>
        </div>
        <div class="info-row">
          <span class="label">收货人</span>
          <span>{{ order.receiver_name }}</span>
        </div>
        <div class="info-row">
          <span class="label">联系电话</span>
          <span>{{ order.receiver_phone }}</span>
        </div>
        <div class="info-row">
          <span class="label">收货地址</span>
          <span>{{ order.receiver_address }}</span>
        </div>
        <div v-if="order.note" class="info-row">
          <span class="label">备注</span>
          <span>{{ order.note }}</span>
        </div>
      </div>
      
      <div class="product-list-card">
        <h3>商品清单</h3>
        <div v-for="item in order.items" :key="item.id" class="product-item">
          <img :src="item.product_image || '/placeholder.png'" class="product-image" />
          <div class="product-info">
            <div class="product-name">{{ item.product_name }}</div>
            <div class="product-meta">
              <span class="price">{{ item.price }}</span>
              <span class="quantity">× {{ item.quantity }}</span>
            </div>
          </div>
          <div class="subtotal">小计：¥{{ (item.price * item.quantity).toFixed(2) }}</div>
        </div>
        
        <div class="order-total">
          订单总额：<span class="price">{{ order.total_amount }}</span>
        </div>
      </div>
      
      <div class="action-bar">
        <template v-if="isBuyer">
          <el-button v-if="order.status === 'pending'" type="primary" @click="handlePay">
            立即支付
          </el-button>
          <el-button v-if="order.status === 'pending'" @click="handleCancel">
            取消订单
          </el-button>
          <el-button v-if="order.status === 'shipped'" type="primary" @click="handleConfirm">
            确认收货
          </el-button>
        </template>
        <template v-else>
          <el-button v-if="order.status === 'paid'" type="primary" @click="handleShip">
            确认发货
          </el-button>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { getOrderDetail, cancelOrder, shipOrder, confirmOrder } from '@/api/order'
import { createPayment, getBalance } from '@/api/payment'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const order = ref(null)
const loading = ref(true)
const balance = ref(0)

const isBuyer = computed(() => order.value?.buyer?.id === userStore.user?.id)

const fetchOrder = async () => {
  loading.value = true
  try {
    const res = await getOrderDetail(route.params.id)
    order.value = res.data
  } catch (error) {
    ElMessage.error('订单不存在')
    router.push({ name: 'Orders' })
  } finally {
    loading.value = false
  }
}

const fetchBalance = async () => {
  try {
    const res = await getBalance()
    balance.value = res.data.balance
  } catch (error) {
    console.error('获取余额失败')
  }
}

const handlePay = async () => {
  await fetchBalance()
  
  try {
    await ElMessageBox.confirm(
      `订单金额：¥${order.value.total_amount}\n账户余额：¥${balance.value}`,
      '确认支付',
      { type: 'info' }
    )
    
    await createPayment({ order_id: order.value.id })
    ElMessage.success('支付成功')
    await fetchOrder()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('支付失败')
    }
  }
}

const handleCancel = async () => {
  try {
    await ElMessageBox.confirm('确定要取消订单吗？', '提示', { type: 'warning' })
    await cancelOrder(order.value.id)
    ElMessage.success('订单已取消')
    await fetchOrder()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('取消失败')
    }
  }
}

const handleShip = async () => {
  try {
    await ElMessageBox.confirm('确定要发货吗？', '提示', { type: 'warning' })
    await shipOrder(order.value.id)
    ElMessage.success('发货成功')
    await fetchOrder()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('发货失败')
    }
  }
}

const handleConfirm = async () => {
  try {
    await ElMessageBox.confirm('确定已收到货物吗？', '提示', { type: 'warning' })
    await confirmOrder(order.value.id)
    ElMessage.success('确认收货成功')
    await fetchOrder()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('确认失败')
    }
  }
}

onMounted(() => {
  fetchOrder()
})
</script>

<style lang="scss" scoped>
.order-detail {
  .detail-content {
    max-width: 800px;
    margin: 0 auto;
    
    .order-status-card {
      background: #fff;
      border-radius: 8px;
      padding: 30px;
      display: flex;
      align-items: center;
      gap: 20px;
      margin-bottom: 20px;
      
      .status-icon {
        width: 80px;
        height: 80px;
        border-radius: 50%;
        background: #f0f7ff;
        display: flex;
        justify-content: center;
        align-items: center;
        color: #409eff;
      }
      
      .status-text {
        h2 {
          margin-bottom: 5px;
        }
        
        p {
          color: #999;
        }
      }
    }
    
    .order-info-card, .product-list-card {
      background: #fff;
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 20px;
      
      h3 {
        margin-bottom: 15px;
        padding-bottom: 10px;
        border-bottom: 1px solid #f0f0f0;
      }
      
      .info-row {
        display: flex;
        padding: 8px 0;
        
        .label {
          width: 100px;
          color: #999;
        }
      }
      
      .product-item {
        display: flex;
        align-items: center;
        gap: 15px;
        padding: 15px 0;
        border-bottom: 1px solid #f0f0f0;
        
        .product-image {
          width: 80px;
          height: 80px;
          object-fit: cover;
          border-radius: 4px;
        }
        
        .product-info {
          flex: 1;
          
          .product-name {
            margin-bottom: 8px;
          }
          
          .product-meta {
            display: flex;
            gap: 15px;
            
            .price {
              color: #ff4d4f;
              
              &::before {
                content: '¥';
              }
            }
            
            .quantity {
              color: #999;
            }
          }
        }
        
        .subtotal {
          color: #ff4d4f;
          font-weight: bold;
        }
      }
      
      .order-total {
        text-align: right;
        padding-top: 15px;
        
        .price {
          color: #ff4d4f;
          font-size: 20px;
          font-weight: bold;
          
          &::before {
            content: '¥';
            font-size: 14px;
          }
        }
      }
    }
    
    .action-bar {
      background: #fff;
      border-radius: 8px;
      padding: 20px;
      display: flex;
      justify-content: flex-end;
      gap: 15px;
    }
  }
}
</style>
