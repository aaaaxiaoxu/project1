<template>
  <div class="profile container">
    <div class="profile-content">
      <div class="sidebar">
        <div class="user-card">
          <el-avatar :size="80" :src="userStore.user?.avatar">
            <el-icon :size="40"><User /></el-icon>
          </el-avatar>
          <div class="user-info">
            <div class="username">{{ userStore.user?.username }}</div>
            <div class="school">{{ userStore.user?.school || '未设置学校' }}</div>
          </div>
        </div>
        
        <el-menu :default-active="activeMenu" @select="handleMenuSelect">
          <el-menu-item index="info">
            <el-icon><User /></el-icon>
            <span>个人信息</span>
          </el-menu-item>
          <el-menu-item index="products">
            <el-icon><Goods /></el-icon>
            <span>我的发布</span>
          </el-menu-item>
          <el-menu-item index="favorites">
            <el-icon><Star /></el-icon>
            <span>我的收藏</span>
          </el-menu-item>
          <el-menu-item index="balance">
            <el-icon><Wallet /></el-icon>
            <span>余额管理</span>
          </el-menu-item>
          <el-menu-item index="password">
            <el-icon><Lock /></el-icon>
            <span>修改密码</span>
          </el-menu-item>
        </el-menu>
      </div>
      
      <div class="main-content">
        <div v-show="activeMenu === 'info'" class="panel">
          <h3>个人信息</h3>
          <el-form :model="profileForm" label-width="100px">
            <el-form-item label="用户名">
              <el-input v-model="profileForm.username" disabled />
            </el-form-item>
            <el-form-item label="昵称">
              <el-input v-model="profileForm.nickname" />
            </el-form-item>
            <el-form-item label="邮箱">
              <el-input v-model="profileForm.email" disabled />
            </el-form-item>
            <el-form-item label="手机号">
              <el-input v-model="profileForm.phone" />
            </el-form-item>
            <el-form-item label="学校">
              <el-input v-model="profileForm.school" />
            </el-form-item>
            <el-form-item label="学号">
              <el-input v-model="profileForm.student_id" disabled />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleUpdateProfile">保存修改</el-button>
            </el-form-item>
          </el-form>
        </div>
        
        <div v-show="activeMenu === 'products'" class="panel">
          <h3>我的发布</h3>
          <div v-if="myProducts.length > 0" class="product-grid">
            <div v-for="product in myProducts" :key="product.id" class="product-card" @click="goToProduct(product.id)">
              <img :src="product.main_image || '/placeholder.png'" class="product-image" />
              <div class="product-info">
                <div class="product-title">{{ product.title }}</div>
                <div class="product-price">¥{{ product.price }}</div>
                <div class="product-status" :class="product.status">{{ getStatusText(product.status) }}</div>
              </div>
            </div>
          </div>
          <el-empty v-else description="还没有发布商品">
            <el-button type="primary" @click="$router.push({ name: 'Publish' })">发布商品</el-button>
          </el-empty>
        </div>
        
        <div v-show="activeMenu === 'favorites'" class="panel">
          <h3>我的收藏</h3>
          <div v-if="favorites.length > 0" class="product-grid">
            <div v-for="product in favorites" :key="product.id" class="product-card" @click="goToProduct(product.id)">
              <img :src="product.main_image || '/placeholder.png'" class="product-image" />
              <div class="product-info">
                <div class="product-title">{{ product.title }}</div>
                <div class="product-price">¥{{ product.price }}</div>
              </div>
            </div>
          </div>
          <el-empty v-else description="还没有收藏商品" />
        </div>
        
        <div v-show="activeMenu === 'balance'" class="panel">
          <h3>余额管理</h3>
          <div class="balance-card">
            <div class="balance-info">
              <span class="label">账户余额</span>
              <span class="amount">¥{{ balance }}</span>
            </div>
            <el-button type="primary" @click="showRechargeDialog">充值</el-button>
          </div>
        </div>
        
        <div v-show="activeMenu === 'password'" class="panel">
          <h3>修改密码</h3>
          <el-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" label-width="100px">
            <el-form-item label="原密码" prop="old_password">
              <el-input v-model="passwordForm.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="passwordForm.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="确认密码" prop="new_password_confirm">
              <el-input v-model="passwordForm.new_password_confirm" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleChangePassword">修改密码</el-button>
            </el-form-item>
          </el-form>
        </div>
      </div>
    </div>
    
    <el-dialog v-model="rechargeDialogVisible" title="余额充值" width="400px">
      <el-form label-width="80px">
        <el-form-item label="充值金额">
          <el-input-number v-model="rechargeAmount" :min="1" :precision="2" :step="10" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rechargeDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleRecharge" :loading="rechargeLoading">确认充值</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { updateProfile, changePassword, getMyProducts, getMyFavorites } from '@/api/user'
import { getBalance, recharge } from '@/api/payment'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()

const activeMenu = ref('info')
const myProducts = ref([])
const favorites = ref([])
const balance = ref(0)
const rechargeDialogVisible = ref(false)
const rechargeAmount = ref(100)
const rechargeLoading = ref(false)

const profileForm = reactive({
  username: '',
  nickname: '',
  email: '',
  phone: '',
  school: '',
  student_id: ''
})

const passwordFormRef = ref(null)
const passwordForm = reactive({
  old_password: '',
  new_password: '',
  new_password_confirm: ''
})

const validatePassword = (rule, value, callback) => {
  if (value !== passwordForm.new_password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6个字符', trigger: 'blur' }
  ],
  new_password_confirm: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validatePassword, trigger: 'blur' }
  ]
}

const handleMenuSelect = (index) => {
  activeMenu.value = index
  
  if (index === 'products') {
    fetchMyProducts()
  } else if (index === 'favorites') {
    fetchFavorites()
  } else if (index === 'balance') {
    fetchBalance()
  }
}

const fetchMyProducts = async () => {
  try {
    const res = await getMyProducts()
    myProducts.value = res.data.items || res.data || []
  } catch (error) {
    console.error('获取商品失败')
  }
}

const fetchFavorites = async () => {
  try {
    const res = await getMyFavorites()
    favorites.value = res.data.items || res.data || []
  } catch (error) {
    console.error('获取收藏失败')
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

const handleUpdateProfile = async () => {
  try {
    await updateProfile(profileForm)
    await userStore.getProfileAction()
    ElMessage.success('保存成功')
  } catch (error) {
    console.error('保存失败')
  }
}

const handleChangePassword = async () => {
  const valid = await passwordFormRef.value.validate().catch(() => false)
  if (!valid) return
  
  try {
    await changePassword(passwordForm)
    ElMessage.success('密码修改成功')
    passwordForm.old_password = ''
    passwordForm.new_password = ''
    passwordForm.new_password_confirm = ''
  } catch (error) {
    console.error('修改失败')
  }
}

const showRechargeDialog = () => {
  rechargeAmount.value = 100
  rechargeDialogVisible.value = true
}

const handleRecharge = async () => {
  rechargeLoading.value = true
  try {
    await recharge({ amount: rechargeAmount.value })
    ElMessage.success('充值成功')
    rechargeDialogVisible.value = false
    await fetchBalance()
  } catch (error) {
    console.error('充值失败')
  } finally {
    rechargeLoading.value = false
  }
}

const goToProduct = (id) => {
  router.push({ name: 'ProductDetail', params: { id } })
}

const getStatusText = (status) => {
  const statusMap = {
    'on_sale': '在售',
    'sold': '已售',
    'off_shelf': '下架'
  }
  return statusMap[status] || status
}

onMounted(async () => {
  const user = userStore.user
  if (user) {
    profileForm.username = user.username || ''
    profileForm.nickname = user.nickname || ''
    profileForm.email = user.email || ''
    profileForm.phone = user.phone || ''
    profileForm.school = user.school || ''
    profileForm.student_id = user.student_id || ''
    balance.value = user.balance || 0
  }
})
</script>

<style lang="scss" scoped>
.profile {
  .profile-content {
    display: flex;
    gap: 20px;
    
    .sidebar {
      width: 250px;
      
      .user-card {
        background: #fff;
        border-radius: 8px;
        padding: 30px 20px;
        text-align: center;
        margin-bottom: 20px;
        
        .user-info {
          margin-top: 15px;
          
          .username {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 5px;
          }
          
          .school {
            font-size: 12px;
            color: #999;
          }
        }
      }
      
      .el-menu {
        background: #fff;
        border-radius: 8px;
        border: none;
        
        :deep(.el-menu-item.is-active) {
          color: #f5a623;
          border-right: 3px solid #f5a623;
        }
      }
    }
    
    .main-content {
      flex: 1;
      
      .panel {
        background: #fff;
        border-radius: 8px;
        padding: 20px;
        min-height: 400px;
        
        h3 {
          margin-bottom: 20px;
          padding-bottom: 10px;
          border-bottom: 1px solid #f0f0f0;
          color: #f5a623;
        }
        
        :deep(.el-button--primary) {
          background-color: #f5a623;
          border-color: #f5a623;
          &:hover {
            background-color: #d4911f;
            border-color: #d4911f;
          }
        }
        
        .product-grid {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 15px;
          
          .product-card {
            border: 1px solid #f0f0f0;
            border-radius: 8px;
            overflow: hidden;
            cursor: pointer;
            transition: all 0.3s;
            
            &:hover {
              box-shadow: 0 2px 12px rgba(245, 166, 35, 0.3);
            }
            
            .product-image {
              width: 100%;
              height: 150px;
              object-fit: cover;
            }
            
            .product-info {
              padding: 10px;
              
              .product-title {
                font-size: 14px;
                margin-bottom: 5px;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
              }
              
              .product-price {
                color: #f5a623;
                font-weight: bold;
              }
              
              .product-status {
                font-size: 12px;
                margin-top: 5px;
                
                &.on_sale { color: #67c23a; }
                &.sold { color: #999; }
                &.off_shelf { color: #f56c6c; }
              }
            }
          }
        }
        
        .balance-card {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 30px;
          background: linear-gradient(135deg, #f5a623 0%, #f7b731 50%, #f5c518 100%);
          border-radius: 8px;
          color: #fff;
          
          .balance-info {
            .label {
              font-size: 14px;
              opacity: 0.8;
            }
            
            .amount {
              font-size: 36px;
              font-weight: bold;
              margin-left: 10px;
            }
          }
        }
      }
    }
  }
}
</style>
