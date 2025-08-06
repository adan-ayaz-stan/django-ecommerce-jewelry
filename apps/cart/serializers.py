from rest_framework import serializers
from .models import Cart, CartItem, SavedItem, SessionCart, SessionCartItem
from products.serializers import ProductListSerializer, ProductVariantSerializer


class CartItemSerializer(serializers.ModelSerializer):
    """Cart item serializer."""
    product = ProductListSerializer(read_only=True)
    product_variant = ProductVariantSerializer(read_only=True)
    subtotal = serializers.SerializerMethodField()
    
    class Meta:
        model = CartItem
        fields = [
            'id', 'product', 'product_variant', 'quantity', 
            'unit_price', 'subtotal', 'added_at'
        ]

    def get_subtotal(self, obj):
        return obj.get_subtotal()


class CartSerializer(serializers.ModelSerializer):
    """Cart serializer with items."""
    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()
    
    class Meta:
        model = Cart
        fields = [
            'id', 'items', 'total_items', 'total_amount', 
            'created_at', 'updated_at'
        ]

    def get_total_items(self, obj):
        return obj.get_total_items()

    def get_total_amount(self, obj):
        return obj.get_total_amount()


class AddToCartSerializer(serializers.Serializer):
    """Add to cart serializer."""
    product_id = serializers.IntegerField()
    product_variant_id = serializers.IntegerField(required=False)
    quantity = serializers.IntegerField(min_value=1, default=1)

    def validate_product_id(self, value):
        from apps.products.models import Product
        try:
            product = Product.objects.get(id=value, is_active=True)
            self.context['product'] = product
            return value
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or inactive.")

    def validate_product_variant_id(self, value):
        if value:
            from apps.products.models import ProductVariant
            try:
                variant = ProductVariant.objects.get(id=value, is_active=True)
                self.context['product_variant'] = variant
                return value
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found or inactive.")
        return value

    def validate(self, attrs):
        product = self.context.get('product')
        variant = self.context.get('product_variant')
        quantity = attrs['quantity']

        # Check stock availability
        if variant:
            if variant.stock_quantity < quantity:
                raise serializers.ValidationError("Insufficient stock for this variant.")
        else:
            if product.stock_quantity < quantity:
                raise serializers.ValidationError("Insufficient stock.")

        return attrs


class UpdateCartItemSerializer(serializers.Serializer):
    """Update cart item serializer."""
    cart_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)

    def validate_cart_item_id(self, value):
        user = self.context['request'].user
        try:
            cart_item = CartItem.objects.get(
                id=value, 
                cart__user=user
            )
            self.context['cart_item'] = cart_item
            return value
        except CartItem.DoesNotExist:
            raise serializers.ValidationError("Cart item not found.")

    def validate(self, attrs):
        cart_item = self.context.get('cart_item')
        quantity = attrs['quantity']

        # Check stock availability
        if cart_item.product_variant:
            if cart_item.product_variant.stock_quantity < quantity:
                raise serializers.ValidationError("Insufficient stock for this variant.")
        else:
            if cart_item.product.stock_quantity < quantity:
                raise serializers.ValidationError("Insufficient stock.")

        return attrs


class RemoveFromCartSerializer(serializers.Serializer):
    """Remove from cart serializer."""
    cart_item_id = serializers.IntegerField()

    def validate_cart_item_id(self, value):
        user = self.context['request'].user
        try:
            cart_item = CartItem.objects.get(
                id=value, 
                cart__user=user
            )
            self.context['cart_item'] = cart_item
            return value
        except CartItem.DoesNotExist:
            raise serializers.ValidationError("Cart item not found.")


class SavedItemSerializer(serializers.ModelSerializer):
    """Saved item serializer."""
    product = ProductListSerializer(read_only=True)
    product_variant = ProductVariantSerializer(read_only=True)
    
    class Meta:
        model = SavedItem
        fields = [
            'id', 'product', 'product_variant', 'saved_at'
        ]


class SaveForLaterSerializer(serializers.Serializer):
    """Save for later serializer."""
    cart_item_id = serializers.IntegerField()

    def validate_cart_item_id(self, value):
        user = self.context['request'].user
        try:
            cart_item = CartItem.objects.get(
                id=value, 
                cart__user=user
            )
            self.context['cart_item'] = cart_item
            return value
        except CartItem.DoesNotExist:
            raise serializers.ValidationError("Cart item not found.")


class MoveToCartSerializer(serializers.Serializer):
    """Move saved item to cart serializer."""
    saved_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, default=1)

    def validate_saved_item_id(self, value):
        user = self.context['request'].user
        try:
            saved_item = SavedItem.objects.get(
                id=value, 
                user=user
            )
            self.context['saved_item'] = saved_item
            return value
        except SavedItem.DoesNotExist:
            raise serializers.ValidationError("Saved item not found.")

    def validate(self, attrs):
        saved_item = self.context.get('saved_item')
        quantity = attrs['quantity']

        # Check stock availability
        if saved_item.product_variant:
            if saved_item.product_variant.stock_quantity < quantity:
                raise serializers.ValidationError("Insufficient stock for this variant.")
        else:
            if saved_item.product.stock_quantity < quantity:
                raise serializers.ValidationError("Insufficient stock.")

        return attrs


class SessionCartItemSerializer(serializers.ModelSerializer):
    """Session cart item serializer for guest users."""
    product = ProductListSerializer(read_only=True)
    product_variant = ProductVariantSerializer(read_only=True)
    subtotal = serializers.SerializerMethodField()
    
    class Meta:
        model = SessionCartItem
        fields = [
            'id', 'product', 'product_variant', 'quantity', 
            'unit_price', 'subtotal', 'added_at'
        ]

    def get_subtotal(self, obj):
        return obj.get_subtotal()


class SessionCartSerializer(serializers.ModelSerializer):
    """Session cart serializer for guest users."""
    items = SessionCartItemSerializer(many=True, read_only=True)
    total_items = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()
    
    class Meta:
        model = SessionCart
        fields = [
            'id', 'session_key', 'items', 'total_items', 
            'total_amount', 'created_at', 'updated_at'
        ]

    def get_total_items(self, obj):
        return obj.get_total_items()

    def get_total_amount(self, obj):
        return obj.get_total_amount()


class CartMergeSerializer(serializers.Serializer):
    """Cart merge serializer for when user logs in."""
    session_key = serializers.CharField()

    def validate_session_key(self, value):
        try:
            session_cart = SessionCart.objects.get(session_key=value)
            self.context['session_cart'] = session_cart
            return value
        except SessionCart.DoesNotExist:
            raise serializers.ValidationError("Session cart not found.")


class CartSummarySerializer(serializers.Serializer):
    """Cart summary serializer for checkout preview."""
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    tax_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    shipping_cost = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    item_count = serializers.IntegerField(read_only=True)
