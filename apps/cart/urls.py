from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.CartViewSet, basename='cart')

app_name = 'cart'

urlpatterns = [
    path('', include(router.urls)),
    path('add/', views.AddToCartView.as_view(), name='add-to-cart'),
    path('update/', views.UpdateCartItemView.as_view(), name='update-cart-item'),
    path('remove/', views.RemoveFromCartView.as_view(), name='remove-from-cart'),
    path('clear/', views.ClearCartView.as_view(), name='clear-cart'),
    path('merge/', views.MergeCartView.as_view(), name='merge-cart'),
    path('saved-items/', views.SavedItemsView.as_view(), name='saved-items'),
]
