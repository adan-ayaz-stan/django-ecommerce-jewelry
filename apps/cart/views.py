from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from .models import Cart, CartItem, SavedItem, SessionCart, SessionCartItem
from .serializers import (
    CartSerializer, CartItemSerializer, SavedItemSerializer,
    AddToCartSerializer, UpdateCartItemSerializer, RemoveFromCartSerializer,
    SaveForLaterSerializer, MoveToCartSerializer, CartSummarySerializer,
    SessionCartSerializer, CartMergeSerializer
)
from products.models import Product, ProductVariant


class CartViewSet(viewsets.ModelViewSet):
    """Cart ViewSet for authenticated users."""
    queryset = Cart.objects.all()
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def get_object(self):
        cart, created = Cart.objects.get_or_create(user=self.request.user)
        return cart

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current user's cart."""
        cart = self.get_object()
        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @action(detail=False, methods=['delete'])
    def clear(self, request):
        """Clear current user's cart."""
        cart = self.get_object()
        cart.items.all().delete()
        return Response({'message': 'Cart cleared successfully.'})

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get cart summary for checkout."""
        cart = self.get_object()
        summary_data = {
            'subtotal': cart.get_total_amount(),
            'tax_amount': 0,  # Implement tax calculation
            'shipping_cost': 0,  # Will be calculated based on shipping method
            'discount_amount': 0,  # Will be calculated if coupon applied
            'total_amount': cart.get_total_amount(),
            'item_count': cart.get_total_items()
        }
        serializer = CartSummarySerializer(summary_data)
        return Response(serializer.data)


class SavedItemViewSet(viewsets.ModelViewSet):
    """Saved items ViewSet."""
    queryset = SavedItem.objects.all()
    serializer_class = SavedItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedItem.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CartDetailView(APIView):
    """Cart detail view."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get current user's cart."""
        cart, created = Cart.objects.get_or_create(user=request.user)
        serializer = CartSerializer(cart)
        return Response(serializer.data)


class AddToCartView(APIView):
    """Add item to cart."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AddToCartSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        product = serializer.context['product']
        product_variant = serializer.context.get('product_variant')
        quantity = serializer.validated_data['quantity']
        
        # Get or create cart
        cart, created = Cart.objects.get_or_create(user=user)
        
        # Check if item already exists in cart
        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            product_variant=product_variant,
            defaults={
                'quantity': quantity,
                'unit_price': product_variant.price if product_variant else product.price
            }
        )
        
        if not item_created:
            # Update quantity if item already exists
            cart_item.quantity += quantity
            cart_item.save()
        
        return Response({
            'message': 'Item added to cart successfully.',
            'cart_item': CartItemSerializer(cart_item).data
        }, status=status.HTTP_201_CREATED)


class UpdateCartItemView(APIView):
    """Update cart item quantity."""
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request):
        serializer = UpdateCartItemSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        cart_item = serializer.context['cart_item']
        cart_item.quantity = serializer.validated_data['quantity']
        cart_item.save()
        
        return Response({
            'message': 'Cart item updated successfully.',
            'cart_item': CartItemSerializer(cart_item).data
        })


class RemoveFromCartView(APIView):
    """Remove item from cart."""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        serializer = RemoveFromCartSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        cart_item = serializer.context['cart_item']
        cart_item.delete()
        
        return Response({'message': 'Item removed from cart successfully.'})


class ClearCartView(APIView):
    """Clear all items from cart."""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        return Response({'message': 'Cart cleared successfully.'})


class MergeCartView(APIView):
    """Merge session cart with user cart when user logs in."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = CartMergeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        session_cart = serializer.context['session_cart']
        user = request.user
        
        # Get or create user cart
        user_cart, created = Cart.objects.get_or_create(user=user)
        
        # Merge session cart items into user cart
        for session_item in session_cart.items.all():
            cart_item, item_created = CartItem.objects.get_or_create(
                cart=user_cart,
                product=session_item.product,
                product_variant=session_item.product_variant,
                defaults={
                    'quantity': session_item.quantity,
                    'unit_price': session_item.unit_price
                }
            )
            
            if not item_created:
                # Merge quantities if item already exists
                cart_item.quantity += session_item.quantity
                cart_item.save()
        
        # Delete session cart
        session_cart.delete()
        
        return Response({
            'message': 'Cart merged successfully.',
            'cart': CartSerializer(user_cart).data
        })


class SavedItemsView(APIView):
    """Get user's saved items."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        saved_items = SavedItem.objects.filter(user=request.user)
        serializer = SavedItemSerializer(saved_items, many=True)
        return Response(serializer.data)


class SaveForLaterView(APIView):
    """Save cart item for later."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = SaveForLaterSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        cart_item = serializer.context['cart_item']
        user = request.user
        
        # Create saved item
        saved_item, created = SavedItem.objects.get_or_create(
            user=user,
            product=cart_item.product,
            product_variant=cart_item.product_variant
        )
        
        # Remove from cart
        cart_item.delete()
        
        return Response({
            'message': 'Item saved for later.',
            'saved_item': SavedItemSerializer(saved_item).data
        })
