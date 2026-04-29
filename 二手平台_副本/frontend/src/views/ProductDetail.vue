<template>
  <div class="product-detail container" v-loading="loading">
    <div v-if="product" class="detail-content">
      <div class="product-main">
        <div class="product-images">
          <div class="main-image">
            <img :src="currentImage || '/placeholder.png'" :alt="product.title" />
          </div>
          <div v-if="product.images?.length > 1" class="image-list">
            <img
              v-for="(img, index) in product.images"
              :key="index"
              :src="img"
              :class="{ active: currentImage === img }"
              @click="currentImage = img"
            />
          </div>
        </div>
        
        <div class="product-info">
          <h1 class="title">{{ product.title }}</h1>
          <div class="price-row">
            <span class="price">{{ product.price }}</span>
            <span v-if="product.original_price" class="original-price">{{ product.original_price }}</span>
          </div>
          
          <div class="info-item">
            <span class="label">成色：</span>
            <span>{{ product.condition_display }}</span>
          </div>
          <div class="info-item">
            <span class="label">库存：</span>
            <span>{{ product.stock }}件</span>
          </div>
          <div class="info-item">
            <span class="label">交易地点：</span>
            <span>{{ product.location || '未设置' }}</span>
          </div>
          <div class="info-item">
            <span class="label">浏览量：</span>
            <span>{{ product.views }}次</span>
          </div>
          
          <div class="seller-card">
            <div class="seller-info">
              <el-avatar :size="48" :src="product.seller?.avatar">
                <el-icon><User /></el-icon>
              </el-avatar>
              <div class="seller-detail">
                <div class="seller-name">{{ product.seller?.username }}</div>
                <div class="seller-school">{{ product.seller?.school || '未设置学校' }}</div>
              </div>
            </div>
            <div class="contact">
              <span>联系方式：{{ product.seller?.phone || '未设置' }}</span>
            </div>
          </div>
          
          <div class="action-buttons">
            <el-button type="primary" size="large" @click="addToCart" :disabled="product.status !== 'on_sale'">
              加入购物车
            </el-button>
            <el-button size="large" @click="toggleFavorite">
              <el-icon><Star /></el-icon>
              {{ isFavorited ? '取消收藏' : '收藏' }}
            </el-button>
          </div>
        </div>
      </div>
      
      <div class="product-desc">
        <h3>商品描述</h3>
        <div class="desc-content">{{ product.description || '暂无描述' }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { useCartStore } from '@/store/cart'
import { getProductDetail, favoriteProduct, unfavoriteProduct } from '@/api/product'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()

const product = ref(null)
const currentImage = ref('')
const loading = ref(true)
const isFavorited = ref(false)

const fetchProduct = async () => {
  loading.value = true
  try {
    const res = await getProductDetail(route.params.id)
    product.value = res.data
    currentImage.value = res.data.images?.[0] || ''
    isFavorited.value = res.data.is_favorited
  } catch (error) {
    ElMessage.error('商品不存在')
    router.push({ name: 'Products' })
  } finally {
    loading.value = false
  }
}

const addToCart = async () => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push({ name: 'Login', query: { redirect: route.fullPath } })
    return
  }
  
  if (product.value.seller?.id === userStore.user?.id) {
    ElMessage.warning('不能购买自己的商品')
    return
  }
  
  try {
    await cartStore.addToCartAction({
      product_id: product.value.id,
      quantity: 1
    })
    ElMessage.success('已加入购物车')
  } catch (error) {
    console.error('加入购物车失败')
  }
}

const toggleFavorite = async () => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    return
  }
  
  try {
    if (isFavorited.value) {
      await unfavoriteProduct(product.value.id)
      isFavorited.value = false
      ElMessage.success('已取消收藏')
    } else {
      await favoriteProduct(product.value.id)
      isFavorited.value = true
      ElMessage.success('收藏成功')
    }
  } catch (error) {
    console.error('操作失败')
  }
}

onMounted(() => {
  fetchProduct()
})
</script>

<style lang="scss" scoped>
.product-detail {
  .detail-content {
    .product-main {
      display: flex;
      gap: 30px;
      background: #fff;
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 20px;
      
      @media (max-width: 900px) {
        flex-direction: column;
      }
      
      .product-images {
        flex: 1;
        
        .main-image {
          width: 100%;
          height: 400px;
          border-radius: 8px;
          overflow: hidden;
          margin-bottom: 10px;
          
          img {
            width: 100%;
            height: 100%;
            object-fit: cover;
          }
        }
        
        .image-list {
          display: flex;
          gap: 10px;
          
          img {
            width: 80px;
            height: 80px;
            object-fit: cover;
            border-radius: 4px;
            cursor: pointer;
            border: 2px solid transparent;
            
            &.active {
              border-color: #f5a623;
            }
          }
        }
      }
      
      .product-info {
        flex: 1;
        
        .title {
          font-size: 20px;
          font-weight: normal;
          margin-bottom: 15px;
          line-height: 1.5;
        }
        
        .price-row {
          margin-bottom: 20px;
          
          .price {
            font-size: 28px;
            color: #f5a623;
          }
        }
        
        .info-item {
          padding: 10px 0;
          border-bottom: 1px solid #f0f0f0;
          
          .label {
            color: #999;
            margin-right: 10px;
          }
        }
        
        .seller-card {
          background: #fff8e6;
          border-radius: 8px;
          padding: 15px;
          margin: 20px 0;
          
          .seller-info {
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 10px;
            
            .seller-name {
              font-weight: bold;
            }
            
            .seller-school {
              font-size: 12px;
              color: #999;
            }
          }
          
          .contact {
            font-size: 14px;
            color: #666;
          }
        }
        
        .action-buttons {
          display: flex;
          gap: 15px;
          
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
    
    .product-desc {
      background: #fff;
      border-radius: 8px;
      padding: 20px;
      
      h3 {
        margin-bottom: 15px;
        padding-bottom: 10px;
        border-bottom: 1px solid #f0f0f0;
        color: #f5a623;
      }
      
      .desc-content {
        line-height: 1.8;
        white-space: pre-wrap;
      }
    }
  }
}
</style>
