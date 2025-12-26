from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.conf import settings
from django.shortcuts import render
from .models import Category, Product, Order, OrderItem, Transaction
from .serializers import (CategorySerializer, ProductSerializer, OrderSerializer,
                          CreateOrderSerializer, TransactionSerializer)
from .vnpay import VNPay
import uuid

# Khởi tạo VNPay
vnpay = VNPay(
    vnp_tmn_code=settings.VNPAY_TMN_CODE,
    vnp_hash_secret=settings.VNPAY_HASH_SECRET,
    vnp_url=settings.VNPAY_URL,
    vnp_return_url=settings.VNPAY_RETURN_URL
)


def get_client_ip(request):
    """Lấy IP của client"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip or '127.0.0.1'


# ========== ViewSets cho REST API ==========

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        search_text = self.request.query_params.get('search', None)
        category_id = self.request.query_params.get('category', None)

        if search_text:
            queryset = queryset.filter(name__icontains=search_text)
        if category_id:
            queryset = queryset.filter(category_id=category_id)

        return queryset


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all().order_by('-created_at')
    serializer_class = OrderSerializer


# ========== Payment Functions ==========

@api_view(['POST'])
def create_order(request):
    """Tạo đơn hàng mới"""
    serializer = CreateOrderSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data

    # Tính tổng tiền
    total = 0
    items_data = data.pop('items')

    for item in items_data:
        product = Product.objects.get(id=item['product_id'])
        price = product.discount_price if product.discount_price else product.price
        total += price * item['quantity']

    # Tạo order
    order = Order.objects.create(
        customer_name=data['customer_name'],
        customer_phone=data['customer_phone'],
        customer_email=data.get('customer_email', ''),
        shipping_address=data['shipping_address'],
        note=data.get('note', ''),
        total_price=total
    )

    # Tạo order items
    for item in items_data:
        product = Product.objects.get(id=item['product_id'])
        price = product.discount_price if product.discount_price else product.price

        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=item['quantity'],
            price=price
        )

    return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def create_payment(request):
    """Tạo link thanh toán VNPay"""
    try:
        order_id = request.data.get('order_id')
        order = Order.objects.get(id=order_id)

        # Tạo transaction
        txn_ref = f"ORD{order.id}_{uuid.uuid4().hex[:8]}"
        transaction = Transaction.objects.create(
            order=order,
            vnp_txn_ref=txn_ref,
            amount=order.total_price,
            status='pending'
        )

        # Tạo URL thanh toán
        order_desc = f"Thanh toan don hang {order.id}"
        ip_addr = get_client_ip(request)

        payment_url = vnpay.create_payment_url(
            order_id=txn_ref,
            amount=float(order.total_price),
            order_desc=order_desc,
            ip_addr=ip_addr
        )

        return Response({
            'payment_url': payment_url,
            'transaction_id': transaction.id,
            'txn_ref': txn_ref
        })

    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def payment_return(request):
    """Xử lý khi VNPay redirect về - Render HTML bridge để mở app"""
    query_params = dict(request.GET)

    # Chuyển list thành string
    for key in query_params:
        if isinstance(query_params[key], list):
            query_params[key] = query_params[key][0]

    # Validate signature
    valid = vnpay.validate_response(query_params.copy())

    vnp_txn_ref = query_params.get('vnp_TxnRef', '')
    vnp_response_code = query_params.get('vnp_ResponseCode', '')
    vnp_transaction_no = query_params.get('vnp_TransactionNo', '')
    vnp_bank_code = query_params.get('vnp_BankCode', '')
    vnp_card_type = query_params.get('vnp_CardType', '')

    # Context để truyền vào template
    context = {
        'pay_status': 'fail',
        'order_id': '',
        'amount': '',
        'code': 'unknown'
    }

    if not valid:
        context['code'] = 'invalid_signature'
        return render(request, 'payment_bridge.html', context)

    if not vnp_txn_ref:
        context['code'] = 'missing_ref'
        return render(request, 'payment_bridge.html', context)

    try:
        transaction = Transaction.objects.get(vnp_txn_ref=vnp_txn_ref)

        # Cập nhật transaction
        transaction.vnp_transaction_no = vnp_transaction_no
        transaction.vnp_response_code = vnp_response_code
        transaction.vnp_bank_code = vnp_bank_code
        transaction.vnp_card_type = vnp_card_type

        if vnp_response_code == '00':
            # Thành công
            transaction.status = 'success'
            transaction.order.status = 'paid'
            transaction.order.save()

            context['pay_status'] = 'success'
            context['order_id'] = str(transaction.order.id)
            context['amount'] = str(int(transaction.amount))
        else:
            # Thất bại
            transaction.status = 'failed'
            context['pay_status'] = 'fail'
            context['code'] = vnp_response_code

        transaction.save()

        # Render HTML bridge
        return render(request, 'payment_bridge.html', context)

    except Transaction.DoesNotExist:
        context['code'] = 'not_found'
        return render(request, 'payment_bridge.html', context)


@api_view(['GET'])
def vnpay_ipn(request):
    """Xử lý IPN từ VNPay (Server-to-Server)"""
    query_params = dict(request.GET)

    for key in query_params:
        if isinstance(query_params[key], list):
            query_params[key] = query_params[key][0]

    # Validate signature
    valid = vnpay.validate_response(query_params.copy())

    if not valid:
        return Response({'RspCode': '97', 'Message': 'Invalid signature'})

    vnp_txn_ref = query_params.get('vnp_TxnRef')
    vnp_response_code = query_params.get('vnp_ResponseCode')
    vnp_transaction_no = query_params.get('vnp_TransactionNo')

    if not vnp_txn_ref:
        return Response({'RspCode': '99', 'Message': 'Missing TxnRef'})

    try:
        transaction = Transaction.objects.get(vnp_txn_ref=vnp_txn_ref)

        # Kiểm tra amount
        vnp_amount = int(query_params.get('vnp_Amount', '0'))
        expected_amount = int(transaction.amount * 100)

        if vnp_amount != expected_amount:
            return Response({'RspCode': '04', 'Message': 'Invalid amount'})

        # Chỉ update nếu còn pending
        if transaction.status == 'pending':
            transaction.vnp_transaction_no = vnp_transaction_no
            transaction.vnp_response_code = vnp_response_code

            if vnp_response_code == '00':
                transaction.status = 'success'
                transaction.order.status = 'paid'
                transaction.order.save()
            else:
                transaction.status = 'failed'

            transaction.save()
            return Response({'RspCode': '00', 'Message': 'Confirm Success'})
        else:
            return Response({'RspCode': '02', 'Message': 'Order already confirmed'})

    except Transaction.DoesNotExist:
        return Response({'RspCode': '01', 'Message': 'Order not found'})