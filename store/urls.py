from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (ProductViewSet, CategoryViewSet, OrderViewSet,
                    create_order, create_payment, payment_return, vnpay_ipn)

router = DefaultRouter()
router.register(r'products', ProductViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'orders', OrderViewSet, basename='order')  # Thêm basename

urlpatterns = [
    # Đặt custom URLs TRƯỚC router
    path('orders/create/', create_order, name='create_order'),
    path('payments/create/', create_payment, name='create_payment'),
    path('payments/return/', payment_return, name='payment_return'),
    path('payments/ipn/', vnpay_ipn, name='vnpay_ipn'),

    # Router URLs
    path('', include(router.urls)),
]