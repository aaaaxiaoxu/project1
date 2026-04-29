from django.contrib import admin
from .models import Category, Product, Favorite

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'parent', 'sort', 'is_active']
    list_filter = ['is_active', 'parent']
    search_fields = ['name']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'price', 'category', 'seller', 'stock', 'condition', 'status', 'views', 'created_at']
    list_filter = ['status', 'condition', 'category']
    search_fields = ['title', 'description', 'seller__username']
    readonly_fields = ['views', 'created_at', 'updated_at']

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'product', 'created_at']
    search_fields = ['user__username', 'product__title']
