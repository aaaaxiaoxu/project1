from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import Category, Product, Favorite
from .serializers import CategorySerializer, CategoryTreeSerializer, ProductListSerializer, ProductDetailSerializer, ProductCreateSerializer, FavoriteSerializer
from common.utils import success_response, error_response

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    
    @action(detail=False)
    def tree(self, request):
        categories = Category.objects.filter(parent__isnull=True, is_active=True)
        serializer = CategoryTreeSerializer(categories, many=True)
        return success_response(serializer.data)

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ProductCreateSerializer
        return ProductListSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_paginated_success_response(self, serializer):
        paginator = self.paginator
        return success_response({
            'total': paginator.page.paginator.count,
            'page': paginator.page.number,
            'page_size': paginator.page.paginator.per_page,
            'items': serializer.data
        })
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.increase_views()
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
    
    def list(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        
        category_id = request.query_params.get('category')
        keyword = request.query_params.get('keyword')
        min_price = request.query_params.get('min_price')
        max_price = request.query_params.get('max_price')
        sort = request.query_params.get('sort', '-created_at')
        status_filter = request.query_params.get('status', 'on_sale')
        
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        if keyword:
            queryset = queryset.filter(
                Q(title__icontains=keyword) | Q(description__icontains=keyword)
            )
        
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        valid_sort_fields = ['price', '-price', 'created_at', '-created_at', 'views', '-views']
        if sort in valid_sort_fields:
            queryset = queryset.order_by(sort)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_success_response(serializer)
        
        serializer = self.get_serializer(queryset, many=True)
        return success_response(serializer.data)
    
    @action(detail=False)
    def search(self, request):
        keyword = request.query_params.get('keyword', '')
        if not keyword:
            return error_response('请输入搜索关键词')
        
        queryset = Product.objects.filter(
            Q(title__icontains=keyword) | Q(description__icontains=keyword),
            status='on_sale'
        )
        
        category_id = request.query_params.get('category')
        min_price = request.query_params.get('min_price')
        max_price = request.query_params.get('max_price')
        
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_success_response(serializer)
        
        serializer = ProductListSerializer(queryset, many=True)
        return success_response(serializer.data)
    
    def perform_create(self, serializer):
        serializer.save(seller=self.request.user)
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.seller != request.user:
            return error_response('无权修改此商品')
        return super().update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.seller != request.user:
            return error_response('无权删除此商品')
        return super().destroy(request, *args, **kwargs)
    
    @action(detail=True, methods=['post'])
    def favorite(self, request, pk=None):
        product = self.get_object()
        favorite, created = Favorite.objects.get_or_create(user=request.user, product=product)
        if created:
            return success_response(message='收藏成功')
        return success_response(message='已收藏')
    
    @action(detail=True, methods=['post'])
    def unfavorite(self, request, pk=None):
        product = self.get_object()
        deleted, _ = Favorite.objects.filter(user=request.user, product=product).delete()
        if deleted:
            return success_response(message='取消收藏成功')
        return success_response(message='未收藏此商品')

class FavoriteViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user)
