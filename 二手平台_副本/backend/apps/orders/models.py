import uuid
from django.db import models, transaction
from django.conf import settings
from apps.products.models import Product

def generate_order_no():
    return f'{uuid.uuid4().hex[:16].upper()}'

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', '待支付'),
        ('paid', '已支付'),
        ('shipped', '已发货'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
        ('refunded', '已退款'),
    ]
    
    order_no = models.CharField(max_length=50, unique=True, default=generate_order_no, verbose_name='订单号')
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='buyer_orders', verbose_name='买家')
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='seller_orders', verbose_name='卖家')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='总金额')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='订单状态')
    receiver_name = models.CharField(max_length=50, verbose_name='收货人')
    receiver_phone = models.CharField(max_length=20, verbose_name='联系电话')
    receiver_address = models.CharField(max_length=255, verbose_name='收货地址')
    note = models.TextField(null=True, blank=True, verbose_name='备注')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'orders_order'
        verbose_name = '订单'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return self.order_no
    
    @classmethod
    def create_from_cart(cls, user, cart_ids, receiver_name, receiver_phone, receiver_address, note=''):
        from apps.cart.models import CartItem
        
        cart_items = CartItem.objects.filter(id__in=cart_ids, user=user, selected=True)
        
        if not cart_items.exists():
            raise ValueError('购物车中没有选中的商品')
        
        cart_items = list(cart_items)
        seller = cart_items[0].product.seller
        
        for item in cart_items:
            if item.product.seller != seller:
                raise ValueError('购物车中包含不同卖家的商品，请分开下单')
            if item.product.status != 'on_sale':
                raise ValueError(f'商品"{item.product.title}"已下架')
            if item.product.stock < item.quantity:
                raise ValueError(f'商品"{item.product.title}"库存不足')
        
        total_amount = sum(item.product.price * item.quantity for item in cart_items)
        
        with transaction.atomic():
            order = cls.objects.create(
                buyer=user,
                seller=seller,
                total_amount=total_amount,
                receiver_name=receiver_name,
                receiver_phone=receiver_phone,
                receiver_address=receiver_address,
                note=note
            )
            
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    product_name=item.product.title,
                    product_image=item.product.main_image or '',
                    price=item.product.price,
                    quantity=item.quantity
                )
                
                item.product.stock -= item.quantity
                if item.product.stock <= 0:
                    item.product.status = 'sold'
                item.product.save()
            
            cart_items.delete()
        
        return order

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='订单')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, verbose_name='商品')
    product_name = models.CharField(max_length=200, verbose_name='商品名称')
    product_image = models.CharField(max_length=255, null=True, blank=True, verbose_name='商品图片')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='单价')
    quantity = models.IntegerField(verbose_name='数量')
    
    class Meta:
        db_table = 'orders_orderitem'
        verbose_name = '订单商品'
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f'{self.order.order_no} - {self.product_name}'
    
    @property
    def total_price(self):
        return self.price * self.quantity
