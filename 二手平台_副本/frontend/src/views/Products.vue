<template>
  <div class="products container">
    <div class="filter-section">
      <div class="filter-left">
        <el-select v-model="filters.category" placeholder="选择分类" clearable @change="handleFilter">
          <el-option
            v-for="cat in categoryStore.categories"
            :key="cat.id"
            :label="cat.name"
            :value="cat.id"
          />
        </el-select>
        
        <el-input
          v-model="filters.keyword"
          placeholder="搜索商品"
          clearable
          @keyup.enter="handleFilter"
          style="width: 200px"
        >
          <template #append>
            <el-button @click="handleFilter">
              <el-icon><Search /></el-icon>
            </el-button>
          </template>
        </el-input>
      </div>
      
      <div class="filter-right">
        <el-select v-model="filters.sort" placeholder="排序方式" @change="handleFilter">
          <el-option label="最新发布" value="-created_at" />
          <el-option label="价格从低到高" value="price" />
          <el-option label="价格从高到低" value="-price" />
          <el-option label="浏览量最高" value="-views" />
        </el-select>
      </div>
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
          <div v-if="product.status !== 'on_sale'" class="sold-tag">
            {{ product.status === 'sold' ? '已售' : '下架' }}
          </div>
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
          <div class="seller-info">
            <el-avatar :size="20" :src="product.seller_avatar">
              <el-icon><User /></el-icon>
            </el-avatar>
            <span>{{ product.seller_name }}</span>
          </div>
        </div>
      </div>
    </div>
    
    <div v-if="products.length === 0 && !loading" class="empty">
      <el-empty description="暂无商品" />
    </div>
    
    <div v-if="total > pageSize" class="pagination">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="handlePageChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useCategoryStore } from '@/store/category'
import { getProducts } from '@/api/product'

const router = useRouter()
const route = useRoute()
const categoryStore = useCategoryStore()

const products = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(12)
const total = ref(0)

const filters = reactive({
  category: '',
  keyword: '',
  sort: '-created_at'
})

const fetchProducts = async () => {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      ...filters
    }
    Object.keys(params).forEach(key => {
      if (!params[key]) delete params[key]
    })
    
    const res = await getProducts(params)
    products.value = res.data.items || []
    total.value = res.data.total || 0
  } catch (error) {
    console.error('获取商品列表失败')
  } finally {
    loading.value = false
  }
}

const handleFilter = () => {
  currentPage.value = 1
  fetchProducts()
}

const handlePageChange = () => {
  fetchProducts()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const goToProduct = (id) => {
  router.push({ name: 'ProductDetail', params: { id } })
}

watch(() => route.query, (newQuery) => {
  if (newQuery.keyword) {
    filters.keyword = newQuery.keyword
  }
  if (newQuery.category) {
    filters.category = parseInt(newQuery.category)
  }
  fetchProducts()
}, { immediate: true })

onMounted(() => {
  if (route.query.keyword) {
    filters.keyword = route.query.keyword
  }
  if (route.query.category) {
    filters.category = parseInt(route.query.category)
  }
  fetchProducts()
})
</script>

<style lang="scss" scoped>
.products {
  .filter-section {
    background: #fff;
    padding: 15px 20px;
    border-radius: 8px;
    margin-bottom: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    .filter-left {
      display: flex;
      gap: 15px;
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
        position: relative;
        
        img {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }
        
        .sold-tag {
          position: absolute;
          top: 10px;
          right: 10px;
          background: rgba(245, 166, 35, 0.9);
          color: #fff;
          padding: 2px 8px;
          border-radius: 4px;
          font-size: 12px;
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
          margin-bottom: 8px;
        }
        
        .seller-info {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          color: #666;
        }
      }
    }
  }
  
  .empty {
    background: #fff;
    border-radius: 8px;
    padding: 60px 0;
  }
  
  .pagination {
    margin-top: 30px;
    display: flex;
    justify-content: center;
  }
}
</style>
