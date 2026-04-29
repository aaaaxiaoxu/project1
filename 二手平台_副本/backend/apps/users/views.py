from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import User
from .serializers import UserRegisterSerializer, UserLoginSerializer, UserSerializer, UserUpdateSerializer, ChangePasswordSerializer
from .authentication import generate_jwt_token
from common.utils import success_response, error_response

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()

    def get_paginated_success_response(self, serializer):
        paginator = self.paginator
        return success_response({
            'total': paginator.page.paginator.count,
            'page': paginator.page.number,
            'page_size': paginator.page.paginator.per_page,
            'items': serializer.data
        })
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserRegisterSerializer
        elif self.action == 'login':
            return UserLoginSerializer
        elif self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        elif self.action == 'change_password':
            return ChangePasswordSerializer
        return UserSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'login']:
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = generate_jwt_token(user)
        return success_response({
            'user_id': user.id,
            'username': user.username,
            'token': tokens['access_token'],
            'refresh_token': tokens['refresh_token']
        }, '注册成功')
    
    @action(methods=['post'], detail=False)
    def login(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return error_response('用户名或密码错误')
        
        if not user.check_password(password):
            return error_response('用户名或密码错误')
        
        if not user.is_active:
            return error_response('账号已被禁用')
        
        tokens = generate_jwt_token(user)
        return success_response({
            'user_id': user.id,
            'username': user.username,
            'token': tokens['access_token'],
            'refresh_token': tokens['refresh_token'],
            'avatar': user.avatar_url
        }, '登录成功')
    
    @action(methods=['get', 'put'], detail=False)
    def profile(self, request):
        if request.method == 'GET':
            serializer = self.get_serializer(request.user)
            return success_response(serializer.data)
        
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, '更新成功')
    
    @action(methods=['post'], detail=False)
    def change_password(self, request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return success_response(message='密码修改成功')
    
    @action(methods=['get'], detail=False)
    def my_products(self, request):
        from apps.products.models import Product
        from apps.products.serializers import ProductListSerializer
        
        products = Product.objects.filter(seller=request.user)
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_success_response(serializer)
        
        serializer = ProductListSerializer(products, many=True)
        return success_response(serializer.data)
    
    @action(methods=['get'], detail=False)
    def my_favorites(self, request):
        from apps.products.models import Favorite
        from apps.products.serializers import ProductListSerializer
        
        favorites = Favorite.objects.filter(user=request.user).select_related('product')
        products = [f.product for f in favorites if f.product]
        
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_success_response(serializer)
        
        serializer = ProductListSerializer(products, many=True)
        return success_response(serializer.data)
