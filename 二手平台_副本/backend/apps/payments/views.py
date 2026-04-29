from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from .models import Payment
from .serializers import PaymentSerializer, PaymentCreateSerializer, RechargeSerializer
from common.utils import success_response, error_response

class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def create_payment(self, request):
        serializer = PaymentCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        try:
            payment = Payment.create_payment(
                user=request.user,
                order_id=serializer.validated_data['order_id'],
                payment_method=serializer.validated_data.get('payment_method', 'balance')
            )
            
            payment.process_payment()
            
            return success_response({
                'payment_no': payment.payment_no,
                'status': payment.status
            }, '支付成功')
        except ValueError as e:
            return error_response(str(e))
    
    @action(detail=False, methods=['post'])
    def recharge(self, request):
        serializer = RechargeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        amount = serializer.validated_data['amount']
        request.user.balance += amount
        request.user.save()
        
        return success_response({
            'balance': str(request.user.balance)
        }, f'充值成功，充值金额：{amount}元')
    
    @action(detail=False)
    def balance(self, request):
        return success_response({
            'balance': str(request.user.balance)
        })
