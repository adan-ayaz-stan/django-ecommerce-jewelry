from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count, Avg
from .models import (
    Category, Product, ProductImage, ProductVariant,
    Review, Wishlist, Collection
)


class ProductImageInline(admin.TabularInline):
    """Product images inline."""
    model = ProductImage
    extra = 1
    readonly_fields = ('created_at',)
    fields = ('image', 'alt_text', 'is_featured', 'order', 'created_at')


class ProductVariantInline(admin.TabularInline):
    """Product variants inline."""
    model = ProductVariant
    extra = 0
    fields = ('type', 'name', 'value', 'price_adjustment', 'stock', 'sku_suffix', 'is_active')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Category admin."""
    
    list_display = (
        'name', 'parent', 'product_count', 'is_active', 
        'created_at', 'updated_at'
    )
    list_filter = ('is_active', 'parent', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description', 'image')
        }),
        ('Hierarchy', {
            'fields': ('parent',)
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('products')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Product admin."""
    
    list_display = (
        'name', 'category', 'price', 'stock', 'is_active', 
        'is_featured', 'review_count', 'average_rating', 'created_at'
    )
    list_filter = (
        'is_active', 'is_featured', 'category', 'material',
        'created_at', 'updated_at'
    )
    search_fields = ('name', 'sku', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at', 'review_count', 'average_rating')
    inlines = [ProductImageInline, ProductVariantInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'category', 'description', 'short_description')
        }),
        ('Pricing', {
            'fields': ('price', 'compare_price', 'cost_price')
        }),
        ('Inventory', {
            'fields': ('stock', 'low_stock_threshold', 'sku', 'barcode')
        }),
        ('Product Details', {
            'fields': ('material', 'weight', 'dimensions')
        }),
        ('Status & Visibility', {
            'fields': ('is_active', 'is_featured', 'is_digital', 'requires_shipping')
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        ('Statistics', {
            'fields': ('review_count', 'average_rating'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def review_count(self, obj):
        return obj.reviews.count()
    review_count.short_description = 'Reviews'

    def average_rating(self, obj):
        avg = obj.reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
        return f"{avg:.1f}" if avg else "No ratings"
    average_rating.short_description = 'Avg Rating'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('category').prefetch_related('reviews')

    actions = ['make_active', 'make_inactive', 'make_featured', 'remove_featured']

    def make_active(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"{queryset.count()} products marked as active.")
    make_active.short_description = "Mark selected products as active"

    def make_inactive(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} products marked as inactive.")
    make_inactive.short_description = "Mark selected products as inactive"

    def make_featured(self, request, queryset):
        queryset.update(is_featured=True)
        self.message_user(request, f"{queryset.count()} products marked as featured.")
    make_featured.short_description = "Mark selected products as featured"

    def remove_featured(self, request, queryset):
        queryset.update(is_featured=False)
        self.message_user(request, f"{queryset.count()} products removed from featured.")
    remove_featured.short_description = "Remove featured status from selected products"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    """Product image admin."""
    
    list_display = ('product', 'image_thumbnail', 'alt_text', 'is_featured', 'order', 'created_at')
    list_filter = ('is_featured', 'created_at')
    search_fields = ('product__name', 'alt_text')
    readonly_fields = ('created_at', 'image_thumbnail')

    def image_thumbnail(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover;" />',
                obj.image.url
            )
        return "No image"
    image_thumbnail.short_description = 'Thumbnail'


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    """Product variant admin."""
    
    list_display = (
        'product', 'type', 'name', 'value', 'price_adjustment', 
        'stock', 'is_active'
    )
    list_filter = ('type', 'is_active')
    search_fields = ('product__name', 'name', 'value')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Review admin."""
    
    list_display = (
        'product', 'user', 'rating', 'title', 'is_verified_purchase',
        'is_approved', 'helpful_count', 'created_at'
    )
    list_filter = (
        'rating', 'is_verified_purchase', 'is_approved', 'created_at'
    )
    search_fields = ('product__name', 'user__email', 'title', 'comment')
    readonly_fields = ('created_at', 'updated_at')

    actions = ['approve_reviews', 'disapprove_reviews']

    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f"{queryset.count()} reviews approved.")
    approve_reviews.short_description = "Approve selected reviews"

    def disapprove_reviews(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f"{queryset.count()} reviews disapproved.")
    disapprove_reviews.short_description = "Disapprove selected reviews"


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    """Wishlist admin."""
    
    list_display = ('user', 'product', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__email', 'product__name')
    readonly_fields = ('created_at',)


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    """Collection admin."""
    
    list_display = (
        'name', 'product_count', 'is_active', 'is_featured', 
        'sort_order', 'created_at'
    )
    list_filter = ('is_active', 'is_featured', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('products',)

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('products')
