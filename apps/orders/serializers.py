from rest_framework import serializers
from decimal import Decimal
from .models import Order, OrderItem, Coupon, CouponUsage, ShippingMethod
from products.serializers import ProductListSerializer, ProductVariantSerializer


class ShippingMethodSerializer(serializers.ModelSerializer):
    """Shipping method serializer."""
    
    class Meta:
        model = ShippingMethod
        fields = [
            'id', 'name', 'description', 'price', 'estimated_days',
            'is_active', 'free_shipping_threshold'
        ]


class CouponSerializer(serializers.ModelSerializer):
    """Coupon serializer."""
    applicable_products = ProductListSerializer(many=True, read_only=True)
    
    class Meta:
        model = Coupon
        fields = [
            'id', 'code', 'discount_type', 'discount_value',
            'minimum_order_amount', 'maximum_discount_amount',
            'usage_limit', 'usage_count', 'valid_from', 'valid_until',
            'applicable_products', 'applicable_categories', 'is_active'
        ]


class CouponValidationSerializer(serializers.Serializer):
    """Coupon validation serializer."""
    code = serializers.CharField()
    order_total = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)

    def validate_code(self, value):
        try:
            coupon = Coupon.objects.get(code=value.upper(), is_active=True)
            self.context['coupon'] = coupon
            return value.upper()
        except Coupon.DoesNotExist:
            raise serializers.ValidationError("Invalid coupon code.")

    def validate(self, attrs):
        coupon = self.context.get('coupon')
        user = self.context['request'].user
        order_total = attrs.get('order_total', Decimal('0.00'))

        # Check if coupon is valid
        if not coupon.is_valid():
            raise serializers.ValidationError("Coupon has expired or is not yet valid.")

        # Check minimum order amount
        if coupon.minimum_order_amount and order_total < coupon.minimum_order_amount:
            raise serializers.ValidationError(
                f"Minimum order amount of ${coupon.minimum_order_amount} required."
            )

        # Check usage limit
        if coupon.usage_limit:
            usage_count = CouponUsage.objects.filter(coupon=coupon, user=user).count()
            if usage_count >= coupon.usage_limit:
                raise serializers.ValidationError("Coupon usage limit exceeded.")

        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    """Order item serializer."""
    product = ProductListSerializer(read_only=True)
    product_variant = ProductVariantSerializer(read_only=True)
    
    class Meta:
        model = OrderItem
        fields = [
            'id', 'product', 'product_variant', 'quantity',
            'unit_price', 'total_price'
        ]


class OrderListSerializer(serializers.ModelSerializer):
    """Order list serializer for order history."""
    item_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'status', 'payment_status',
            'total_amount', 'item_count', 'created_at'
        ]

    def get_item_count(self, obj):
        return obj.items.count()


class OrderDetailSerializer(serializers.ModelSerializer):
    """Order detail serializer with complete information."""
    items = OrderItemSerializer(many=True, read_only=True)
    coupon = CouponSerializer(read_only=True)
    shipping_method = ShippingMethodSerializer(read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'status', 'payment_status',
            'payment_method', 'payment_intent_id', 'subtotal',
            'tax_amount', 'shipping_cost', 'discount_amount',
            'total_amount', 'currency', 'shipping_address',
            'billing_address', 'items', 'coupon', 'shipping_method',
            'notes', 'created_at', 'updated_at'
        ]


class OrderCreateSerializer(serializers.ModelSerializer):
    """Order creation serializer."""
    items = serializers.ListField(write_only=True)
    coupon_code = serializers.CharField(required=False, allow_blank=True)
    
    class Meta:
        model = Order
        fields = [
            'shipping_address', 'billing_address', 'shipping_method',
            'items', 'coupon_code', 'notes'
        ]

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Order must contain at least one item.")
        
        for item in value:
            if not all(k in item for k in ['product_id', 'quantity']):
                raise serializers.ValidationError(
                    "Each item must include product_id and quantity."
                )
            if item['quantity'] <= 0:
                raise serializers.ValidationError("Quantity must be greater than 0.")
        
        return value

    def validate_coupon_code(self, value):
        if value:
            try:
                coupon = Coupon.objects.get(code=value.upper(), is_active=True)
                if not coupon.is_valid():
                    raise serializers.ValidationError("Coupon has expired or is not yet valid.")
                return value.upper()
            except Coupon.DoesNotExist:
                raise serializers.ValidationError("Invalid coupon code.")
        return value

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        coupon_code = validated_data.pop('coupon_code', None)
        user = self.context['request'].user
        
        # Create order
        order = Order.objects.create(user=user, **validated_data)
        
        # Add coupon if provided
        if coupon_code:
            coupon = Coupon.objects.get(code=coupon_code)
            order.coupon = coupon
            order.save()
        
        # Create order items (this would be implemented in the view)
        # The actual item creation logic would go here
        
        return order


class CheckoutSerializer(serializers.Serializer):
    """Checkout serializer for payment processing."""
    shipping_address = serializers.JSONField()
    billing_address = serializers.JSONField()
    shipping_method_id = serializers.IntegerField()
    payment_method = serializers.CharField()
    coupon_code = serializers.CharField(required=False, allow_blank=True)
    save_payment_method = serializers.BooleanField(default=False)

    def validate_shipping_method_id(self, value):
        try:
            shipping_method = ShippingMethod.objects.get(id=value, is_active=True)
            self.context['shipping_method'] = shipping_method
            return value
        except ShippingMethod.DoesNotExist:
            raise serializers.ValidationError("Invalid shipping method.")

    def validate_payment_method(self, value):
        allowed_methods = ['stripe', 'paypal', 'apple_pay', 'google_pay']
        if value not in allowed_methods:
            raise serializers.ValidationError("Invalid payment method.")
        return value


class PaymentIntentSerializer(serializers.Serializer):
    """Payment intent serializer for Stripe integration."""
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    currency = serializers.CharField(default='usd')
    payment_method_types = serializers.ListField(
        child=serializers.CharField(),
        default=['card']
    )


class PaymentConfirmationSerializer(serializers.Serializer):
    """Payment confirmation serializer."""
    payment_intent_id = serializers.CharField()
    payment_method_id = serializers.CharField(required=False)
