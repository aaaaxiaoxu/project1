from rest_framework import serializers
from .models import Category, Product, Favorite

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'parent', 'icon', 'sort', 'is_active']

class CategoryTreeSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'icon', 'children']
    
    def get_children(self, obj):
        children = Category.objects.filter(parent=obj, is_active=True)
        return CategoryTreeSerializer(children, many=True).data

class ProductListSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source='seller.username', read_only=True)
    seller_avatar = serializers.SerializerMethodField()
    main_image = serializers.ReadOnlyField()
    category_name = serializers.CharField(source='category.name', read_only=True)
    condition_display = serializers.CharField(source='get_condition_display', read_only=True)
    
    class Meta:
        model = Product
        fields = ['id', 'title', 'price', 'original_price', 'main_image', 'images', 'condition', 'condition_display', 'views', 'status', 'category_name', 'seller_name', 'seller_avatar', 'location', 'created_at']
    
    def get_seller_avatar(self, obj):
        return obj.seller.avatar_url if obj.seller else None

class ProductDetailSerializer(serializers.ModelSerializer):
    seller = serializers.SerializerMethodField()
    category = CategorySerializer(read_only=True)
    condition_display = serializers.CharField(source='get_condition_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_favorited = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = ['id', 'title', 'description', 'price', 'original_price', 'category', 'seller', 'stock', 'condition', 'condition_display', 'images', 'views', 'status', 'status_display', 'location', 'is_favorited', 'created_at', 'updated_at']
    
    def get_seller(self, obj):
        return {
            'id': obj.seller.id,
            'username': obj.seller.username,
            'avatar': obj.seller.avatar_url,
            'phone': obj.seller.phone,
            'school': obj.seller.school
        }
    
    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(user=request.user, product=obj).exists()
        return False

class ProductCreateSerializer(serializers.ModelSerializer):
    category_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Product
        fields = ['title', 'description', 'price', 'original_price', 'category_id', 'stock', 'condition', 'images', 'location']
    
    def validate_category_id(self, value):
        try:
            Category.objects.get(id=value)
        except Category.DoesNotExist:
            raise serializers.ValidationError('分类不存在')
        return value
    
    def create(self, validated_data):
        category_id = validated_data.pop('category_id')
        validated_data['category_id'] = category_id
        validated_data['seller'] = self.context['request'].user
        return Product.objects.create(**validated_data)
    
    def update(self, instance, validated_data):
        if 'category_id' in validated_data:
            instance.category_id = validated_data.pop('category_id')
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

class FavoriteSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    
    class Meta:
        model = Favorite
        fields = ['id', 'product', 'created_at']
