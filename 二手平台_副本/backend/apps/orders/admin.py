from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'product_name', 'product_image', 'price', 'quantity']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'order_no', 'buyer', 'seller', 'total_amount', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['order_no', 'buyer__username', 'seller__username']
    readonly_fields = ['order_no', 'total_amount', 'created_at', 'updated_at']
    inlines = [OrderItemInline]

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'product_name', 'price', 'quantity']
    search_fields = ['order__order_no', 'product_name']
