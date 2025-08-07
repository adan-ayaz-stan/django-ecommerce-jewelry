from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.OrderViewSet, basename='orders')
router.register(r'coupons', views.CouponViewSet, basename='coupons')

app_name = 'orders'

urlpatterns = [
    path('', include(router.urls)),
    path('create-payment-intent/', views.CreatePaymentIntentView.as_view(), name='create-payment-intent'),
    path('confirm-payment/', views.ConfirmPaymentView.as_view(), name='confirm-payment'),
    path('stripe-webhook/', views.StripeWebhookView.as_view(), name='stripe-webhook'),
    path('shipping-methods/', views.ShippingMethodListView.as_view(), name='shipping-methods'),
    path('validate-coupon/', views.ValidateCouponView.as_view(), name='validate-coupon'),
    # path('<uuid:order_id>/refund/', views.RefundView.as_view(), name='refund-order'),
]
