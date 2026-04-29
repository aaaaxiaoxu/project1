from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from .models import CartItem
from .serializers import CartItemSerializer, CartListSerializer
from common.utils import success_response, error_response

class CartViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return CartItem.objects.filter(user=self.request.user).select_related('product', 'product__seller', 'product__category')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CartListSerializer
        return CartItemSerializer
    
    def list(self, request):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        
        selected_items = queryset.filter(selected=True)
        total_price = sum(item.total_price for item in selected_items)
        total_count = selected_items.count()
        
        return success_response({
            'items': serializer.data,
            'total_price': str(total_price),
            'total_count': total_count
        })
    
    @action(detail=False, methods=['post'])
    def select_all(self, request):
        CartItem.objects.filter(user=request.user).update(selected=True)
        return success_response(message='全选成功')
    
    @action(detail=False, methods=['post'])
    def unselect_all(self, request):
        CartItem.objects.filter(user=request.user).update(selected=False)
        return success_response(message='取消全选成功')
    
    @action(detail=False, methods=['post'])
    def clear(self, request):
        CartItem.objects.filter(user=request.user).delete()
        return success_response(message='购物车已清空')
    
    @action(detail=False, methods=['post'])
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        if not ids:
            return error_response('请选择要删除的商品')
        
        CartItem.objects.filter(user=request.user, id__in=ids).delete()
        return success_response(message='删除成功')
