import uuid
from django.db import models, transaction
from django.conf import settings
from apps.orders.models import Order

def generate_payment_no():
    return f'PAY{uuid.uuid4().hex[:16].upper()}'

class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('balance', '余额支付'),
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待支付'),
        ('success', '支付成功'),
        ('failed', '支付失败'),
        ('refunded', '已退款'),
    ]
    
    payment_no = models.CharField(max_length=50, unique=True, default=generate_payment_no, verbose_name='支付流水号')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments', verbose_name='订单')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments', verbose_name='用户')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='支付金额')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='balance', verbose_name='支付方式')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='支付状态')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'payments_payment'
        verbose_name = '支付记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return self.payment_no
    
    def process_payment(self):
        if self.status != 'pending':
            raise ValueError('支付状态不正确')
        
        if self.payment_method == 'balance':
            with transaction.atomic():
                user = self.user
                if user.balance < self.amount:
                    raise ValueError('余额不足')
                
                user.balance -= self.amount
                user.save()
                
                from django.utils import timezone
                self.status = 'success'
                self.paid_at = timezone.now()
                self.save()
                
                self.order.status = 'paid'
                self.order.save()
                
                return True
        else:
            raise ValueError('暂不支持该支付方式')
    
    @classmethod
    def create_payment(cls, user, order_id, payment_method='balance'):
        try:
            order = Order.objects.get(id=order_id, buyer=user, status='pending')
        except Order.DoesNotExist:
            raise ValueError('订单不存在或状态不正确')
        
        payment = cls.objects.create(
            order=order,
            user=user,
            amount=order.total_amount,
            payment_method=payment_method
        )
        
        return payment
