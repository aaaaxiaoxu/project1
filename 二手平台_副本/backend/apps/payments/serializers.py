from rest_framework import serializers
from .models import Payment

class PaymentSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    order_no = serializers.CharField(source='order.order_no', read_only=True)
    
    class Meta:
        model = Payment
        fields = ['id', 'payment_no', 'order_no', 'amount', 'payment_method', 'payment_method_display', 'status', 'status_display', 'paid_at', 'created_at']

class PaymentCreateSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    payment_method = serializers.ChoiceField(choices=['balance', 'alipay', 'wechat'], default='balance')
    
    def validate_order_id(self, value):
        from apps.orders.models import Order
        user = self.context['request'].user
        try:
            order = Order.objects.get(id=value, buyer=user, status='pending')
        except Order.DoesNotExist:
            raise serializers.ValidationError('订单不存在或状态不正确')
        return value

class RechargeSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)
