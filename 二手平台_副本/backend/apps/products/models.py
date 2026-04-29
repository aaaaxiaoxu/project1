from django.db import models
from django.conf import settings

class Category(models.Model):
    name = models.CharField(max_length=50, verbose_name='分类名称')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, verbose_name='父分类')
    icon = models.CharField(max_length=255, null=True, blank=True, verbose_name='图标')
    sort = models.IntegerField(default=0, verbose_name='排序')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    
    class Meta:
        db_table = 'products_category'
        verbose_name = '商品分类'
        verbose_name_plural = verbose_name
        ordering = ['sort', '-id']
    
    def __str__(self):
        return self.name

class Product(models.Model):
    CONDITION_CHOICES = [
        ('new', '全新'),
        ('almost_new', '几乎全新'),
        ('good', '九成新'),
        ('fair', '八成新'),
        ('acceptable', '一般'),
    ]
    
    STATUS_CHOICES = [
        ('on_sale', '在售'),
        ('sold', '已售'),
        ('off_shelf', '下架'),
    ]
    
    title = models.CharField(max_length=200, verbose_name='商品标题')
    description = models.TextField(null=True, blank=True, verbose_name='商品描述')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='价格')
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='原价')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, verbose_name='分类')
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='products', verbose_name='卖家')
    stock = models.IntegerField(default=1, verbose_name='库存')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='good', verbose_name='新旧程度')
    images = models.JSONField(default=list, verbose_name='商品图片列表')
    views = models.IntegerField(default=0, verbose_name='浏览量')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='on_sale', verbose_name='状态')
    location = models.CharField(max_length=100, null=True, blank=True, verbose_name='交易地点')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'products_product'
        verbose_name = '商品'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
    
    def increase_views(self):
        self.views += 1
        self.save(update_fields=['views'])
    
    @property
    def main_image(self):
        if self.images:
            return self.images[0]
        return None

class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorites', verbose_name='用户')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='favorited_by', verbose_name='商品')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'products_favorite'
        verbose_name = '收藏'
        verbose_name_plural = verbose_name
        unique_together = ['user', 'product']
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.product.title}'
