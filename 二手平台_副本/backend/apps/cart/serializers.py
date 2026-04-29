from rest_framework import serializers
from .models import CartItem
from apps.products.serializers import ProductListSerializer

class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    total_price = serializers.ReadOnlyField()
    product_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_id', 'quantity', 'selected', 'total_price', 'created_at']
    
    def validate_product_id(self, value):
        from apps.products.models import Product
        try:
            product = Product.objects.get(id=value, status='on_sale')
        except Product.DoesNotExist:
            raise serializers.ValidationError('商品不存在或已下架')
        return value
    
    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('数量必须大于0')
        return value
    
    def create(self, validated_data):
        product_id = validated_data.pop('product_id')
        user = self.context['request'].user
        
        from apps.products.models import Product
        product = Product.objects.get(id=product_id)
        
        if product.seller == user:
            raise serializers.ValidationError('不能购买自己的商品')
        
        cart_item, created = CartItem.objects.get_or_create(
            user=user,
            product=product,
            defaults={'quantity': validated_data.get('quantity', 1)}
        )
        
        if not created:
            cart_item.quantity += validated_data.get('quantity', 1)
            cart_item.save()
        
        return cart_item
    
    def update(self, instance, validated_data):
        if 'quantity' in validated_data:
            instance.quantity = validated_data['quantity']
        if 'selected' in validated_data:
            instance.selected = validated_data['selected']
        instance.save()
        return instance

class CartListSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    total_price = serializers.ReadOnlyField()
    
    class Meta:
        model = CartItem
        fields = ['id', 'product', 'quantity', 'selected', 'total_price', 'created_at']
