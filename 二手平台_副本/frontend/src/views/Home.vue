<template>
  <div class="home">
    <div class="container">
      <div class="category-section">
        <h3>商品分类</h3>
        <div class="category-list">
          <div
            v-for="category in categoryStore.categories"
            :key="category.id"
            class="category-item"
            @click="goToCategory(category.id)"
          >
            <el-icon :size="32"><Folder /></el-icon>
            <span>{{ category.name }}</span>
          </div>
        </div>
      </div>
      
      <div class="product-section">
        <div class="section-header">
          <h3>最新商品</h3>
          <router-link :to="{ name: 'Products' }">查看更多 ></router-link>
        </div>
        
        <div class="product-grid">
          <div
            v-for="product in products"
            :key="product.id"
            class="product-card"
            @click="goToProduct(product.id)"
          >
            <div class="product-image">
              <img :src="product.main_image || '/placeholder.png'" :alt="product.title" />
            </div>
            <div class="product-info">
              <h4 class="product-title">{{ product.title }}</h4>
              <div class="product-price">
                <span class="price">{{ product.price }}</span>
                <span v-if="product.original_price" class="original-price">{{ product.original_price }}</span>
              </div>
              <div class="product-meta">
                <span>{{ product.condition_display }}</span>
                <span>{{ product.views }}人浏览</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useCategoryStore } from '@/store/category'
import { getProducts } from '@/api/product'

const router = useRouter()
const categoryStore = useCategoryStore()

const products = ref([])

const goToCategory = (categoryId) => {
  router.push({ name: 'Products', query: { category: categoryId } })
}

const goToProduct = (productId) => {
  router.push({ name: 'ProductDetail', params: { id: productId } })
}

onMounted(async () => {
  try {
    const res = await getProducts({ page_size: 8 })
    products.value = res.data.items || []
  } catch (error) {
    console.error('获取商品列表失败')
  }
})
</script>

<style lang="scss" scoped>
.home {
  .category-section {
    background: #fff;
    border-radius: 8px;
    padding: 20px;
    margin-bottom: 20px;
    
    h3 {
      margin-bottom: 15px;
      font-size: 16px;
      color: #f5a623;
    }
    
    .category-list {
      display: flex;
      gap: 20px;
      flex-wrap: wrap;
      
      .category-item {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 8px;
        padding: 15px 25px;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.3s;
        
        &:hover {
          background: #fff8e6;
          color: #f5a623;
        }
        
        span {
          font-size: 14px;
        }
      }
    }
  }
  
  .product-section {
    .section-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 15px;
      
      h3 {
        font-size: 16px;
        color: #f5a623;
      }
      
      a {
        color: #f5a623;
        font-size: 14px;
      }
    }
    
    .product-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 20px;
      
      @media (max-width: 1200px) {
        grid-template-columns: repeat(3, 1fr);
      }
      
      @media (max-width: 900px) {
        grid-template-columns: repeat(2, 1fr);
      }
    }
    
    .product-card {
      background: #fff;
      border-radius: 8px;
      overflow: hidden;
      cursor: pointer;
      transition: all 0.3s;
      
      &:hover {
        transform: translateY(-5px);
        box-shadow: 0 4px 12px rgba(245, 166, 35, 0.3);
      }
      
      .product-image {
        width: 100%;
        height: 200px;
        overflow: hidden;
        
        img {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }
      }
      
      .product-info {
        padding: 15px;
        
        .product-title {
          font-size: 14px;
          font-weight: normal;
          margin-bottom: 10px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        
        .product-price {
          margin-bottom: 8px;
        }
        
        .product-meta {
          display: flex;
          justify-content: space-between;
          font-size: 12px;
          color: #999;
        }
      }
    }
  }
}
</style>
