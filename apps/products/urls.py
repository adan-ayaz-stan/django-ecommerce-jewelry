from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.ProductViewSet, basename='products')
router.register(r'categories', views.CategoryViewSet, basename='categories')
router.register(r'collections', views.CollectionViewSet, basename='collections')
router.register(r'reviews', views.ReviewViewSet, basename='reviews')
router.register(r'wishlist', views.WishlistViewSet, basename='wishlist')

app_name = 'products'

urlpatterns = [
    path('', include(router.urls)),
    path('search/', views.ProductSearchView.as_view(), name='product-search'),
]
