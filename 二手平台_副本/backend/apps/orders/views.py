from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction, models
from .models import Order, OrderItem
from .serializers import OrderListSerializer, OrderDetailSerializer, OrderCreateSerializer
from common.utils import success_response, error_response

class OrderViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Order.objects.filter(
            models.Q(buyer=self.request.user) | models.Q(seller=self.request.user)
        ).prefetch_related('items')
        
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        role = self.request.query_params.get('role')
        if role == 'buyer':
            queryset = queryset.filter(buyer=self.request.user)
        elif role == 'seller':
            queryset = queryset.filter(seller=self.request.user)
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        elif self.action == 'retrieve':
            return OrderDetailSerializer
        return OrderListSerializer
    
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            order = Order.create_from_cart(
                user=request.user,
                cart_ids=serializer.validated_data['cart_ids'],
                receiver_name=serializer.validated_data['receiver_name'],
                receiver_phone=serializer.validated_data['receiver_phone'],
                receiver_address=serializer.validated_data['receiver_address'],
                note=serializer.validated_data.get('note', '')
            )
        except ValueError as e:
            return error_response(str(e))
        
        return success_response({
            'order_id': order.id,
            'order_no': order.order_no,
            'total_amount': str(order.total_amount)
        }, '订单创建成功')
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        
        if order.buyer != request.user:
            return error_response('无权操作此订单')
        
        if order.status != 'pending':
            return error_response('只能取消待支付的订单')
        
        with transaction.atomic():
            for item in order.items.all():
                if item.product:
                    item.product.stock += item.quantity
                    if item.product.status == 'sold':
                        item.product.status = 'on_sale'
                    item.product.save()
            
            order.status = 'cancelled'
            order.save()
        
        return success_response(message='订单已取消')
    
    @action(detail=True, methods=['post'])
    def ship(self, request, pk=None):
        order = self.get_object()
        
        if order.seller != request.user:
            return error_response('无权操作此订单')
        
        if order.status != 'paid':
            return error_response('只能发货已支付的订单')
        
        order.status = 'shipped'
        order.save()
        
        return success_response(message='发货成功')
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        order = self.get_object()
        
        if order.buyer != request.user:
            return error_response('无权操作此订单')
        
        if order.status != 'shipped':
            return error_response('只能确认已发货的订单')
        
        with transaction.atomic():
            order.seller.balance += order.total_amount
            order.seller.save()
            
            order.status = 'completed'
            order.save()
        
        return success_response(message='确认收货成功')
