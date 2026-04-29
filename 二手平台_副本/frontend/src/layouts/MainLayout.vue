<template>
  <div class="main-layout">
    <header class="header">
      <div class="container header-content">
        <div class="logo" @click="$router.push('/home')">
          <el-icon><Shop /></el-icon>
          <span>校园二手交易平台</span>
        </div>
        
        <div class="search-box">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索商品..."
            @keyup.enter="handleSearch"
          >
            <template #append>
              <el-button @click="handleSearch">
                <el-icon><Search /></el-icon>
              </el-button>
            </template>
          </el-input>
        </div>
        
        <nav class="nav">
          <router-link :to="{ name: 'Products' }" class="nav-item">商品列表</router-link>
          <template v-if="userStore.isLoggedIn">
            <router-link :to="{ name: 'Publish' }" class="nav-item">
              <el-button type="primary" size="small">发布商品</el-button>
            </router-link>
            <router-link :to="{ name: 'Cart' }" class="nav-item cart-link">
              <el-badge :value="cartStore.totalCount" :hidden="cartStore.totalCount === 0">
                <el-icon :size="20"><ShoppingCart /></el-icon>
              </el-badge>
            </router-link>
            <el-dropdown @command="handleCommand">
              <span class="user-info">
                <el-avatar :size="32" :src="userStore.user?.avatar">
                  <el-icon><User /></el-icon>
                </el-avatar>
                <span class="username">{{ userStore.user?.username }}</span>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                  <el-dropdown-item command="orders">我的订单</el-dropdown-item>
                  <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
          <template v-else>
            <router-link to="/login" class="nav-item">登录</router-link>
            <router-link to="/register" class="nav-item">
              <el-button type="primary" size="small">注册</el-button>
            </router-link>
          </template>
        </nav>
      </div>
    </header>
    
    <main class="main">
      <router-view />
    </main>
    
    <footer class="footer">
      <div class="container">
        <p>© 2024 校园二手交易平台 - 让闲置物品流转起来</p>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { useCartStore } from '@/store/cart'
import { useCategoryStore } from '@/store/category'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()
const categoryStore = useCategoryStore()

const searchKeyword = ref('')

const handleSearch = () => {
  if (searchKeyword.value.trim()) {
    router.push({ name: 'Products', query: { keyword: searchKeyword.value } })
  }
}

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push({ name: 'Profile' })
  } else if (command === 'orders') {
    router.push({ name: 'Orders' })
  } else if (command === 'logout') {
    userStore.logout()
    cartStore.cartItems = []
    cartStore.totalCount = 0
    ElMessage.success('已退出登录')
    router.push('/')
  }
}

onMounted(async () => {
  categoryStore.getCategoryTreeAction()
  if (userStore.isLoggedIn) {
    try {
      await userStore.getProfileAction()
      await cartStore.getCartAction()
    } catch (error) {
      console.error('获取用户信息失败')
    }
  }
})
</script>

<style lang="scss" scoped>
.main-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: #fff;
  box-shadow: 0 2px 8px rgba(245, 166, 35, 0.2);
  position: sticky;
  top: 0;
  z-index: 100;
  
  .header-content {
    height: 60px;
    display: flex;
    align-items: center;
    gap: 30px;
  }
  
  .logo {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 18px;
    font-weight: bold;
    color: #f5a623;
    cursor: pointer;
    
    .el-icon {
      font-size: 24px;
    }
  }
  
  .search-box {
    flex: 1;
    max-width: 500px;
  }
  
  .nav {
    display: flex;
    align-items: center;
    gap: 20px;
    
    .nav-item {
      color: #333;
      transition: color 0.3s;
      
      &:hover {
        color: #f5a623;
      }
    }
    
    .cart-link {
      display: flex;
      align-items: center;
    }
    
    .user-info {
      display: flex;
      align-items: center;
      gap: 8px;
      cursor: pointer;
      
      .username {
        color: #333;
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

.main {
  flex: 1;
  padding: 20px 0;
  background-color: #fffbf0;
}

.footer {
  background: #f5a623;
  color: #fff;
  padding: 20px 0;
  text-align: center;
}
</style>
