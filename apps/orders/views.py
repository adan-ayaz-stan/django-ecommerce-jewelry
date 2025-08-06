from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.conf import settings
from decimal import Decimal
import stripe
from .models import Order, OrderItem, Coupon, CouponUsage, ShippingMethod
from .serializers import (
    OrderListSerializer, OrderDetailSerializer, OrderCreateSerializer,
    CouponSerializer, CouponValidationSerializer, ShippingMethodSerializer,
    CheckoutSerializer, PaymentIntentSerializer, PaymentConfirmationSerializer
)
from products.models import Product, ProductVariant
from cart.models import Cart, CartItem

# Configure Stripe
stripe.api_key = getattr(settings, 'STRIPE_SECRET_KEY', '')


class OrderViewSet(viewsets.ModelViewSet):
    """Order ViewSet for order management."""
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        elif self.action in ['retrieve']:
            return OrderDetailSerializer
        return OrderListSerializer

    def get_queryset(self):
        if self.request.user.is_staff:
            return Order.objects.all().order_by('-created_at')
        return Order.objects.filter(user=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an order."""
        order = self.get_object()
        
        if order.status not in ['pending', 'confirmed']:
            return Response(
                {'error': 'Order cannot be cancelled at this stage.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = 'cancelled'
        order.save()
        
        return Response({'message': 'Order cancelled successfully.'})

    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get user's order history."""
        orders = self.get_queryset()
        page = self.paginate_queryset(orders)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)


class CouponViewSet(viewsets.ReadOnlyModelViewSet):
    """Coupon ViewSet for coupon management."""
    queryset = Coupon.objects.filter(is_active=True)
    serializer_class = CouponSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['post'])
    def validate(self, request):
        """Validate a coupon code."""
        serializer = CouponValidationSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        coupon = serializer.context['coupon']
        order_total = serializer.validated_data.get('order_total', Decimal('0.00'))
        
        # Calculate discount
        if coupon.discount_type == 'percentage':
            discount_amount = (order_total * coupon.discount_value) / 100
            if coupon.maximum_discount_amount:
                discount_amount = min(discount_amount, coupon.maximum_discount_amount)
        else:  # fixed amount
            discount_amount = coupon.discount_value
        
        return Response({
            'valid': True,
            'coupon': CouponSerializer(coupon).data,
            'discount_amount': discount_amount,
            'final_total': order_total - discount_amount
        })


class ShippingMethodViewSet(viewsets.ReadOnlyModelViewSet):
    """Shipping method ViewSet."""
    queryset = ShippingMethod.objects.filter(is_active=True)
    serializer_class = ShippingMethodSerializer
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=['get'])
    def calculate(self, request):
        """Calculate shipping cost for cart."""
        cart_total = request.query_params.get('cart_total', 0)
        try:
            cart_total = Decimal(str(cart_total))
        except (ValueError, TypeError):
            cart_total = Decimal('0.00')
        
        shipping_methods = []
        for method in self.get_queryset():
            cost = method.price
            if method.free_shipping_threshold and cart_total >= method.free_shipping_threshold:
                cost = Decimal('0.00')
            
            shipping_methods.append({
                'id': method.id,
                'name': method.name,
                'description': method.description,
                'cost': cost,
                'estimated_days': method.estimated_days,
                'is_free': cost == 0
            })
        
        return Response({'shipping_methods': shipping_methods})


class CheckoutView(APIView):
    """Checkout view for processing orders."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        
        # Get user's cart
        try:
            cart = Cart.objects.get(user=user)
            cart_items = cart.items.all()
        except Cart.DoesNotExist:
            return Response(
                {'error': 'Cart is empty.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not cart_items.exists():
            return Response(
                {'error': 'Cart is empty.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calculate totals
        subtotal = cart.get_total_amount()
        shipping_method = serializer.context['shipping_method']
        shipping_cost = shipping_method.price
        
        # Apply free shipping if applicable
        if shipping_method.free_shipping_threshold and subtotal >= shipping_method.free_shipping_threshold:
            shipping_cost = Decimal('0.00')
        
        # Apply coupon discount if provided
        discount_amount = Decimal('0.00')
        coupon = None
        coupon_code = serializer.validated_data.get('coupon_code')
        if coupon_code:
            try:
                coupon = Coupon.objects.get(code=coupon_code, is_active=True)
                if coupon.is_valid():
                    if coupon.discount_type == 'percentage':
                        discount_amount = (subtotal * coupon.discount_value) / 100
                        if coupon.maximum_discount_amount:
                            discount_amount = min(discount_amount, coupon.maximum_discount_amount)
                    else:
                        discount_amount = coupon.discount_value
            except Coupon.DoesNotExist:
                pass
        
        tax_amount = Decimal('0.00')  # Implement tax calculation as needed
        total_amount = subtotal + shipping_cost + tax_amount - discount_amount
        
        # Create order
        order = Order.objects.create(
            user=user,
            status='pending',
            payment_status='pending',
            payment_method=serializer.validated_data['payment_method'],
            subtotal=subtotal,
            tax_amount=tax_amount,
            shipping_cost=shipping_cost,
            discount_amount=discount_amount,
            total_amount=total_amount,
            shipping_address=serializer.validated_data['shipping_address'],
            billing_address=serializer.validated_data['billing_address'],
            shipping_method=shipping_method,
            coupon=coupon
        )
        
        # Create order items
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                product_variant=cart_item.product_variant,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price
            )
        
        # Clear cart after successful order creation
        cart_items.delete()
        
        return Response({
            'order': OrderDetailSerializer(order).data,
            'message': 'Order created successfully.'
        }, status=status.HTTP_201_CREATED)


class CreatePaymentIntentView(APIView):
    """Create Stripe payment intent."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PaymentIntentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Create payment intent with Stripe
            intent = stripe.PaymentIntent.create(
                amount=int(serializer.validated_data['amount'] * 100),  # Convert to cents
                currency=serializer.validated_data['currency'],
                payment_method_types=serializer.validated_data['payment_method_types'],
                metadata={'user_id': request.user.id}
            )
            
            return Response({
                'client_secret': intent.client_secret,
                'payment_intent_id': intent.id
            })
            
        except stripe.error.StripeError as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )


class ConfirmPaymentView(APIView):
    """Confirm payment and update order status."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PaymentConfirmationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        payment_intent_id = serializer.validated_data['payment_intent_id']
        
        try:
            # Retrieve payment intent from Stripe
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            
            if intent.status == 'succeeded':
                # Find and update the order
                try:
                    order = Order.objects.get(
                        payment_intent_id=payment_intent_id,
                        user=request.user
                    )
                    order.payment_status = 'completed'
                    order.status = 'confirmed'
                    order.save()
                    
                    return Response({
                        'order': OrderDetailSerializer(order).data,
                        'message': 'Payment confirmed successfully.'
                    })
                    
                except Order.DoesNotExist:
                    return Response(
                        {'error': 'Order not found.'}, 
                        status=status.HTTP_404_NOT_FOUND
                    )
            else:
                return Response(
                    {'error': 'Payment not completed.'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except stripe.error.StripeError as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )


class StripeWebhookView(APIView):
    """Stripe webhook handler."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        endpoint_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', '')

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
        except ValueError:
            return Response(status=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        # Handle the event
        if event['type'] == 'payment_intent.succeeded':
            payment_intent = event['data']['object']
            # Update order status
            try:
                order = Order.objects.get(payment_intent_id=payment_intent['id'])
                order.payment_status = 'completed'
                order.status = 'confirmed'
                order.save()
            except Order.DoesNotExist:
                pass

        return Response(status=status.HTTP_200_OK)


class ShippingMethodListView(APIView):
    """Get available shipping methods."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        shipping_methods = ShippingMethod.objects.filter(is_active=True)
        serializer = ShippingMethodSerializer(shipping_methods, many=True)
        return Response(serializer.data)


class ValidateCouponView(APIView):
    """Validate coupon code."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = CouponValidationSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        coupon = serializer.context['coupon']
        order_total = serializer.validated_data.get('order_total', Decimal('0.00'))
        
        # Calculate discount
        if coupon.discount_type == 'percentage':
            discount_amount = (order_total * coupon.discount_value) / 100
            if coupon.maximum_discount_amount:
                discount_amount = min(discount_amount, coupon.maximum_discount_amount)
        else:  # fixed amount
            discount_amount = coupon.discount_value
        
        return Response({
            'valid': True,
            'coupon': CouponSerializer(coupon).data,
            'discount_amount': discount_amount,
            'final_total': order_total - discount_amount
        })
