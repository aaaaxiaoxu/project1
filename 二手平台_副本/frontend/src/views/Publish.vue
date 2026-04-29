<template>
  <div class="publish container">
    <div class="publish-form">
      <h2>发布商品</h2>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="商品标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入商品标题" maxlength="200" show-word-limit />
        </el-form-item>
        
        <el-form-item label="商品描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            placeholder="请详细描述商品情况"
            :rows="5"
            maxlength="1000"
            show-word-limit
          />
        </el-form-item>
        
        <el-form-item label="商品分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="请选择分类">
            <el-option
              v-for="cat in categoryStore.categories"
              :key="cat.id"
              :label="cat.name"
              :value="cat.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="商品价格" prop="price">
          <el-input-number v-model="form.price" :min="0" :precision="2" :step="1" />
          <span class="unit">元</span>
        </el-form-item>
        
        <el-form-item label="原价">
          <el-input-number v-model="form.original_price" :min="0" :precision="2" :step="1" />
          <span class="unit">元（选填）</span>
        </el-form-item>
        
        <el-form-item label="新旧程度" prop="condition">
          <el-select v-model="form.condition" placeholder="请选择新旧程度">
            <el-option label="全新" value="new" />
            <el-option label="几乎全新" value="almost_new" />
            <el-option label="九成新" value="good" />
            <el-option label="八成新" value="fair" />
            <el-option label="一般" value="acceptable" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="库存数量" prop="stock">
          <el-input-number v-model="form.stock" :min="1" :max="999" />
          <span class="unit">件</span>
        </el-form-item>
        
        <el-form-item label="交易地点">
          <el-input v-model="form.location" placeholder="如：图书馆门口、食堂等" />
        </el-form-item>
        
        <el-form-item label="商品图片">
          <el-upload
            v-model:file-list="fileList"
            action="/api/v1/upload/"
            list-type="picture-card"
            :on-success="handleUploadSuccess"
            :on-remove="handleRemove"
            :limit="5"
          >
            <el-icon><Plus /></el-icon>
            <template #tip>
              <div class="el-upload__tip">最多上传5张图片</div>
            </template>
          </el-upload>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" size="large" :loading="loading" @click="handleSubmit">
            发布商品
          </el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useCategoryStore } from '@/store/category'
import { createProduct } from '@/api/product'
import { ElMessage } from 'element-plus'

const router = useRouter()
const categoryStore = useCategoryStore()

const formRef = ref(null)
const loading = ref(false)
const fileList = ref([])

const form = reactive({
  title: '',
  description: '',
  category_id: '',
  price: 0,
  original_price: null,
  condition: 'good',
  stock: 1,
  location: '',
  images: []
})

const rules = {
  title: [{ required: true, message: '请输入商品标题', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  price: [{ required: true, message: '请输入价格', trigger: 'blur' }],
  condition: [{ required: true, message: '请选择新旧程度', trigger: 'change' }],
  stock: [{ required: true, message: '请输入库存', trigger: 'blur' }]
}

const handleUploadSuccess = (response, file) => {
  if (response.code === 200) {
    form.images.push(response.data.url)
  }
}

const handleRemove = (file) => {
  const index = form.images.findIndex(img => img === file.url || img === file.response?.data?.url)
  if (index > -1) {
    form.images.splice(index, 1)
  }
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  
  loading.value = true
  try {
    await createProduct(form)
    ElMessage.success('发布成功')
    router.push({ name: 'Profile' })
  } catch (error) {
    console.error('发布失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  categoryStore.getCategoryTreeAction()
})
</script>

<style lang="scss" scoped>
.publish {
  .publish-form {
    max-width: 700px;
    margin: 0 auto;
    background: #fff;
    border-radius: 8px;
    padding: 30px;
    
    h2 {
      margin-bottom: 30px;
      text-align: center;
      color: #f5a623;
    }
    
    .unit {
      margin-left: 10px;
      color: #999;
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
