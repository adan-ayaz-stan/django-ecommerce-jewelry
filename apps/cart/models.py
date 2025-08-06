from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal


class Cart(models.Model):
    """Shopping cart for authenticated users."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cart'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.user.email}"

    @property
    def total_items(self):
        """Get total number of items in cart."""
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self):
        """Calculate cart subtotal."""
        return sum(item.total_price for item in self.items.all())

    @property
    def is_empty(self):
        """Check if cart is empty."""
        return not self.items.exists()

    def clear(self):
        """Remove all items from cart."""
        self.items.all().delete()

    def add_item(self, product, quantity=1, variant=None):
        """Add or update item in cart."""
        cart_item, created = CartItem.objects.get_or_create(
            cart=self,
            product=product,
            product_variant=variant,
            defaults={'quantity': quantity}
        )
        
        if not created:
            cart_item.quantity += quantity
            cart_item.save()
        
        return cart_item

    def remove_item(self, product, variant=None):
        """Remove item from cart."""
        try:
            item = self.items.get(product=product, product_variant=variant)
            item.delete()
            return True
        except CartItem.DoesNotExist:
            return False

    def update_item_quantity(self, product, quantity, variant=None):
        """Update item quantity in cart."""
        try:
            item = self.items.get(product=product, product_variant=variant)
            if quantity <= 0:
                item.delete()
            else:
                item.quantity = quantity
                item.save()
            return True
        except CartItem.DoesNotExist:
            return False


class CartItem(models.Model):
    """Individual items in a shopping cart."""
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    product_variant = models.ForeignKey(
        'products.ProductVariant',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['cart', 'product', 'product_variant']

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def unit_price(self):
        """Get unit price including variant adjustments."""
        price = self.product.price
        if self.product_variant:
            price += self.product_variant.price_adjustment
        return price

    @property
    def total_price(self):
        """Calculate total price for this cart item."""
        return self.unit_price * self.quantity

    @property
    def is_available(self):
        """Check if item is still available."""
        if not self.product.is_active:
            return False
        
        available_stock = self.product.stock
        if self.product_variant:
            available_stock = self.product_variant.stock
        
        return available_stock >= self.quantity

    def save(self, *args, **kwargs):
        # Update cart's updated_at timestamp
        super().save(*args, **kwargs)
        self.cart.save()


class SessionCart(models.Model):
    """Shopping cart for anonymous users using session."""
    session_key = models.CharField(max_length=40, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Session Cart {self.session_key}"

    @property
    def total_items(self):
        """Get total number of items in cart."""
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self):
        """Calculate cart subtotal."""
        return sum(item.total_price for item in self.items.all())

    @property
    def is_empty(self):
        """Check if cart is empty."""
        return not self.items.exists()

    def clear(self):
        """Remove all items from cart."""
        self.items.all().delete()

    def merge_with_user_cart(self, user):
        """Merge session cart with user's cart."""
        user_cart, created = Cart.objects.get_or_create(user=user)
        
        for session_item in self.items.all():
            user_cart.add_item(
                product=session_item.product,
                quantity=session_item.quantity,
                variant=session_item.product_variant
            )
        
        # Clear session cart after merging
        self.clear()
        return user_cart


class SessionCartItem(models.Model):
    """Individual items in a session shopping cart."""
    cart = models.ForeignKey(SessionCart, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    product_variant = models.ForeignKey(
        'products.ProductVariant',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['cart', 'product', 'product_variant']

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def unit_price(self):
        """Get unit price including variant adjustments."""
        price = self.product.price
        if self.product_variant:
            price += self.product_variant.price_adjustment
        return price

    @property
    def total_price(self):
        """Calculate total price for this cart item."""
        return self.unit_price * self.quantity

    @property
    def is_available(self):
        """Check if item is still available."""
        if not self.product.is_active:
            return False
        
        available_stock = self.product.stock
        if self.product_variant:
            available_stock = self.product_variant.stock
        
        return available_stock >= self.quantity

    def save(self, *args, **kwargs):
        # Update cart's updated_at timestamp
        super().save(*args, **kwargs)
        self.cart.save()


class SavedItem(models.Model):
    """Items saved for later by users."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    product_variant = models.ForeignKey(
        'products.ProductVariant',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    quantity = models.PositiveIntegerField(default=1)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'product', 'product_variant']

    def __str__(self):
        return f"Saved: {self.product.name} by {self.user.email}"

    def move_to_cart(self):
        """Move this saved item to user's cart."""
        cart, created = Cart.objects.get_or_create(user=self.user)
        cart.add_item(
            product=self.product,
            quantity=self.quantity,
            variant=self.product_variant
        )
        self.delete()
        return True
