<template>
  <div class="orders container">
    <div class="order-tabs">
      <el-radio-group v-model="activeRole" @change="fetchOrders">
        <el-radio-button label="buyer">我买的</el-radio-button>
        <el-radio-button label="seller">我卖的</el-radio-button>
      </el-radio-group>
      
      <el-select v-model="activeStatus" placeholder="订单状态" clearable @change="fetchOrders">
        <el-option label="全部" value="" />
        <el-option label="待支付" value="pending" />
        <el-option label="已支付" value="paid" />
        <el-option label="已发货" value="shipped" />
        <el-option label="已完成" value="completed" />
        <el-option label="已取消" value="cancelled" />
      </el-select>
    </div>
    
    <div v-if="orders.length > 0" class="order-list">
      <div v-for="order in orders" :key="order.id" class="order-card" @click="goToDetail(order.id)">
        <div class="order-header">
          <span class="order-no">订单号：{{ order.order_no }}</span>
          <span class="order-status" :class="order.status">{{ order.status_display }}</span>
        </div>
        
        <div class="order-items">
          <div v-for="item in order.items" :key="item.id" class="order-item">
            <img :src="item.product_image || '/placeholder.png'" class="item-image" />
            <div class="item-info">
              <div class="item-name">{{ item.product_name }}</div>
              <div class="item-price">¥{{ item.price }} × {{ item.quantity }}</div>
            </div>
          </div>
        </div>
        
        <div class="order-footer">
          <div class="order-total">
            共 {{ order.items.length }} 件商品，合计：<span class="price">{{ order.total_amount }}</span>
          </div>
          <div class="order-actions">
            <template v-if="activeRole === 'buyer'">
              <el-button v-if="order.status === 'pending'" type="primary" @click.stop="handlePay(order)">
                去支付
              </el-button>
              <el-button v-if="order.status === 'pending'" @click.stop="handleCancel(order.id)">
                取消订单
              </el-button>
              <el-button v-if="order.status === 'shipped'" type="primary" @click.stop="handleConfirm(order.id)">
                确认收货
              </el-button>
            </template>
            <template v-else>
              <el-button v-if="order.status === 'paid'" type="primary" @click.stop="handleShip(order.id)">
                发货
              </el-button>
            </template>
            <el-button @click.stop="goToDetail(order.id)">查看详情</el-button>
          </div>
        </div>
      </div>
    </div>
    
    <el-empty v-else description="暂无订单" />
    
    <div v-if="total > pageSize" class="pagination">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="fetchOrders"
      />
    </div>
    
    <el-dialog v-model="payDialogVisible" title="订单支付" width="400px">
      <div class="pay-dialog">
        <p>订单金额：<span class="price">{{ selectedOrder?.total_amount }}</span></p>
        <p>账户余额：<span class="balance">¥{{ balance }}</span></p>
      </div>
      <template #footer>
        <el-button @click="payDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handlePayment" :loading="payLoading">
          确认支付
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getOrders, cancelOrder, shipOrder, confirmOrder } from '@/api/order'
import { createPayment, getBalance } from '@/api/payment'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const route = useRoute()

const activeRole = ref('buyer')
const activeStatus = ref('')
const orders = ref([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)

const payDialogVisible = ref(false)
const selectedOrder = ref(null)
const balance = ref(0)
const payLoading = ref(false)

const fetchOrders = async () => {
  try {
    const res = await getOrders({
      page: currentPage.value,
      page_size: pageSize.value,
      role: activeRole.value,
      status: activeStatus.value
    })
    orders.value = res.data.items || res.data.results || []
    total.value = res.data.total || res.data.count || 0
  } catch (error) {
    console.error('获取订单失败')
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

const goToDetail = (id) => {
  router.push({ name: 'OrderDetail', params: { id } })
}

const handlePay = async (order) => {
  selectedOrder.value = order
  await fetchBalance()
  payDialogVisible.value = true
}

const handlePayment = async () => {
  payLoading.value = true
  try {
    await createPayment({ order_id: selectedOrder.value.id })
    ElMessage.success('支付成功')
    payDialogVisible.value = false
    await fetchOrders()
  } catch (error) {
    console.error('支付失败')
  } finally {
    payLoading.value = false
  }
}

const handleCancel = async (id) => {
  try {
    await ElMessageBox.confirm('确定要取消订单吗？', '提示', { type: 'warning' })
    await cancelOrder(id)
    ElMessage.success('订单已取消')
    await fetchOrders()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('取消失败')
    }
  }
}

const handleShip = async (id) => {
  try {
    await ElMessageBox.confirm('确定要发货吗？', '提示', { type: 'warning' })
    await shipOrder(id)
    ElMessage.success('发货成功')
    await fetchOrders()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('发货失败')
    }
  }
}

const handleConfirm = async (id) => {
  try {
    await ElMessageBox.confirm('确定已收到货物吗？', '提示', { type: 'warning' })
    await confirmOrder(id)
    ElMessage.success('确认收货成功')
    await fetchOrders()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('确认失败')
    }
  }
}

onMounted(() => {
  fetchOrders()
})
</script>

<style lang="scss" scoped>
.orders {
  .order-tabs {
    display: flex;
    justify-content: space-between;
    margin-bottom: 20px;
  }
  
  .order-list {
    .order-card {
      background: #fff;
      border-radius: 8px;
      margin-bottom: 15px;
      cursor: pointer;
      
      &:hover {
        box-shadow: 0 2px 12px rgba(245, 166, 35, 0.3);
      }
      
      .order-header {
        display: flex;
        justify-content: space-between;
        padding: 15px 20px;
        border-bottom: 1px solid #f0f0f0;
        
        .order-no {
          color: #666;
        }
        
        .order-status {
          font-weight: bold;
          
          &.pending { color: #f5a623; }
          &.paid { color: #409eff; }
          &.shipped { color: #67c23a; }
          &.completed { color: #67c23a; }
          &.cancelled { color: #999; }
        }
      }
      
      .order-items {
        padding: 15px 20px;
        
        .order-item {
          display: flex;
          gap: 15px;
          margin-bottom: 10px;
          
          &:last-child {
            margin-bottom: 0;
          }
          
          .item-image {
            width: 60px;
            height: 60px;
            object-fit: cover;
            border-radius: 4px;
          }
          
          .item-info {
            flex: 1;
            
            .item-name {
              margin-bottom: 5px;
            }
            
            .item-price {
              font-size: 12px;
              color: #999;
            }
          }
        }
      }
      
      .order-footer {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 15px 20px;
        border-top: 1px solid #f0f0f0;
        
        .order-total {
          .price {
            color: #f5a623;
            font-size: 18px;
            font-weight: bold;
            
            &::before {
              content: '¥';
              font-size: 14px;
            }
          }
        }
        
        .order-actions {
          display: flex;
          gap: 10px;
          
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
    }
  }
  
  .pagination {
    margin-top: 20px;
    display: flex;
    justify-content: center;
  }
  
  .pay-dialog {
    text-align: center;
    
    p {
      margin-bottom: 15px;
      font-size: 16px;
    }
    
    .price {
      color: #f5a623;
      font-size: 24px;
      font-weight: bold;
      
      &::before {
        content: '¥';
        font-size: 16px;
      }
    }
    
    .balance {
      color: #67c23a;
      font-weight: bold;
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
</style>
