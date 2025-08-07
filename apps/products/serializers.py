from rest_framework import serializers
from .models import (
    Category, Product, ProductImage, ProductVariant, 
    Review, Wishlist, Collection
)


class CategorySerializer(serializers.ModelSerializer):
    """Category serializer with hierarchy support."""
    children = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            'id', 'name', 'slug', 'description', 'image', 
            'parent', 'children', 'is_active', 'meta_title',
            'meta_description', 'product_count'
        ]

    def get_children(self, obj):
        if obj.children.exists():
            return CategorySerializer(obj.children.filter(is_active=True), many=True).data
        return []

    def get_product_count(self, obj):
        return obj.products.filter(is_active=True).count()


class ProductImageSerializer(serializers.ModelSerializer):
    """Product image serializer."""
    
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_featured', 'order']


class ProductVariantSerializer(serializers.ModelSerializer):
    """Product variant serializer."""
    
    class Meta:
        model = ProductVariant
        fields = [
            'id', 'type', 'name', 'value', 'price_adjustment', 
            'stock', 'sku_suffix', 'is_active'
        ]


class ProductListSerializer(serializers.ModelSerializer):
    """Product list serializer for product listings."""
    category = CategorySerializer(read_only=True)
    primary_image = serializers.SerializerMethodField()
    price_range = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'category', 'primary_image',
            'price', 'compare_price', 'price_range', 'is_featured',
            'average_rating', 'review_count', 'created_at'
        ]

    def get_primary_image(self, obj):
        primary_image = obj.images.filter(is_featured=True).first()
        if primary_image:
            return ProductImageSerializer(primary_image).data
        return None

    def get_price_range(self, obj):
        variants = obj.variants.filter(is_active=True)
        if variants.exists():
            prices = [obj.price + (v.price_adjustment or 0) for v in variants]
            return {
                'min_price': min(prices),
                'max_price': max(prices)
            }
        return {
            'min_price': obj.price,
            'max_price': obj.price
        }

    def get_average_rating(self, obj):
        return obj.average_rating()

    def get_review_count(self, obj):
        return obj.reviews.filter(is_approved=True).count()


class ProductDetailSerializer(serializers.ModelSerializer):
    """Product detail serializer with complete information."""
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    reviews = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'description', 'short_description', 'category', 'sku',
            'price', 'compare_price', 'cost_price', 'stock', 'low_stock_threshold',
            'weight', 'dimensions', 'material', 'barcode',
            'images', 'variants', 'is_active', 'is_featured', 'is_digital', 'requires_shipping',
            'meta_title', 'meta_description', 'average_rating',
            'review_count', 'reviews', 'in_stock', 'created_at', 'updated_at'
        ]

    def get_reviews(self, obj):
        recent_reviews = obj.reviews.filter(is_approved=True).order_by('-created_at')[:5]
        return ReviewSerializer(recent_reviews, many=True).data

    def get_average_rating(self, obj):
        return obj.average_rating()

    def get_review_count(self, obj):
        return obj.reviews.filter(is_approved=True).count()

    def get_in_stock(self, obj):
        return obj.is_in_stock


class ReviewSerializer(serializers.ModelSerializer):
    """Product review serializer."""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_avatar = serializers.CharField(source='user.profile.avatar.url', read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'user', 'user_name', 'user_avatar', 'rating',
            'title', 'comment', 'is_verified_purchase', 'is_approved',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'is_verified_purchase', 'is_approved']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Review creation serializer."""
    
    class Meta:
        model = Review
        fields = ['product', 'rating', 'title', 'comment']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class WishlistSerializer(serializers.ModelSerializer):
    """Wishlist serializer."""
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'product', 'created_at']
        read_only_fields = ['user']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class WishlistCreateSerializer(serializers.ModelSerializer):
    """Wishlist creation serializer."""
    
    class Meta:
        model = Wishlist
        fields = ['product']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        wishlist_item, created = Wishlist.objects.get_or_create(
            user=validated_data['user'],
            product=validated_data['product']
        )
        return wishlist_item


class CollectionSerializer(serializers.ModelSerializer):
    """Collection serializer."""
    products = ProductListSerializer(many=True, read_only=True)
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = [
            'id', 'name', 'slug', 'description', 'image',
            'is_active', 'is_featured', 'products', 'product_count',
            'created_at'
        ]

    def get_product_count(self, obj):
        return obj.products.filter(is_active=True).count()


class CollectionListSerializer(serializers.ModelSerializer):
    """Collection list serializer without products."""
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = [
            'id', 'name', 'slug', 'description', 'image',
            'is_active', 'is_featured', 'product_count', 'created_at'
        ]

    def get_product_count(self, obj):
        return obj.products.filter(is_active=True).count()
