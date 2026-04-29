from rest_framework import serializers
from .models import Order, OrderItem

class OrderItemSerializer(serializers.ModelSerializer):
    total_price = serializers.ReadOnlyField()
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'product_image', 'price', 'quantity', 'total_price']

class OrderListSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    buyer_name = serializers.CharField(source='buyer.username', read_only=True)
    seller_name = serializers.CharField(source='seller.username', read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'order_no', 'buyer_name', 'seller_name', 'total_amount', 'status', 'status_display', 'items', 'created_at']

class OrderDetailSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    buyer = serializers.SerializerMethodField()
    seller = serializers.SerializerMethodField()
    
    class Meta:
        model = Order
        fields = ['id', 'order_no', 'buyer', 'seller', 'total_amount', 'status', 'status_display', 'items', 'receiver_name', 'receiver_phone', 'receiver_address', 'note', 'created_at', 'updated_at']
    
    def get_buyer(self, obj):
        return {
            'id': obj.buyer.id,
            'username': obj.buyer.username,
            'avatar': obj.buyer.avatar_url,
            'phone': obj.buyer.phone
        }
    
    def get_seller(self, obj):
        return {
            'id': obj.seller.id,
            'username': obj.seller.username,
            'avatar': obj.seller.avatar_url,
            'phone': obj.seller.phone
        }

class OrderCreateSerializer(serializers.Serializer):
    cart_ids = serializers.ListField(child=serializers.IntegerField())
    receiver_name = serializers.CharField(max_length=50)
    receiver_phone = serializers.CharField(max_length=20)
    receiver_address = serializers.CharField(max_length=255)
    note = serializers.CharField(required=False, allow_blank=True, default='')
    
    def validate_cart_ids(self, value):
        if not value:
            raise serializers.ValidationError('请选择要购买的商品')
        return value
