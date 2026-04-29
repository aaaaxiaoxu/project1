from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'payment_no', 'order', 'user', 'amount', 'payment_method', 'status', 'paid_at', 'created_at']
    list_filter = ['status', 'payment_method']
    search_fields = ['payment_no', 'order__order_no', 'user__username']
    readonly_fields = ['payment_no', 'paid_at', 'created_at']
