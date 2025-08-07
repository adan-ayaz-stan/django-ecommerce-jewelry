"""
URL configuration for jewelry_store project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

# Create API router
router = DefaultRouter()

# Import and register viewsets
# TODO: Import viewsets when they are created
# from users.views import UserViewSet
# from products.views import ProductViewSet, CategoryViewSet
# from orders.views import OrderViewSet
# from cart.views import CartViewSet

# router.register(r'users', UserViewSet)
# router.register(r'products', ProductViewSet)
# router.register(r'categories', CategoryViewSet)
# router.register(r'orders', OrderViewSet)
# router.register(r'cart', CartViewSet)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    # API Authentication
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    # API Routes
    path('api/v1/', include(router.urls)),
    path('api/auth/', include('rest_framework.urls')),  # Browsable API login
    
    # App URLs
    path('api/v1/users/', include('users.urls')),
    path('api/v1/products/', include('products.urls')),
    path('api/v1/orders/', include('orders.urls')),
    path('api/v1/cart/', include('cart.urls')),
    path('api/v1/core/', include('core.urls')),
    
    # Frontend routes (for SPA)
    # path('', include('frontend.urls')),  # TODO: Add when frontend is implemented
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom admin configuration
admin.site.site_header = "Jewelry Store Administration"
admin.site.site_title = "Jewelry Store Admin"
admin.site.index_title = "Welcome to Jewelry Store Administration"
