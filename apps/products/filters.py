import django_filters
from django.db.models import Q
from .models import Product, Category


class ProductFilter(django_filters.FilterSet):
    """Product filter for advanced filtering."""
    
    name = django_filters.CharFilter(lookup_expr='icontains')
    category = django_filters.ModelChoiceFilter(
        queryset=Category.objects.filter(is_active=True),
        field_name='category'
    )
    category_slug = django_filters.CharFilter(
        field_name='category__slug',
        lookup_expr='exact'
    )
    min_price = django_filters.NumberFilter(
        field_name='price',
        lookup_expr='gte'
    )
    max_price = django_filters.NumberFilter(
        field_name='price',
        lookup_expr='lte'
    )
    is_featured = django_filters.BooleanFilter()
    material = django_filters.CharFilter(lookup_expr='icontains')
    
    # Custom filter for price range
    price_range = django_filters.CharFilter(method='filter_price_range')
    
    # Custom filter for search across multiple fields
    search = django_filters.CharFilter(method='filter_search')

    class Meta:
        model = Product
        fields = [
            'name', 'category', 'category_slug', 'min_price', 'max_price',
            'is_featured', 'material', 'price_range', 'search'
        ]

    def filter_price_range(self, queryset, name, value):
        """Filter by predefined price ranges."""
        price_ranges = {
            'under-50': {'max_price': 50},
            '50-100': {'min_price': 50, 'max_price': 100},
            '100-200': {'min_price': 100, 'max_price': 200},
            '200-500': {'min_price': 200, 'max_price': 500},
            'over-500': {'min_price': 500},
        }
        
        if value in price_ranges:
            price_filter = price_ranges[value]
            if 'min_price' in price_filter:
                queryset = queryset.filter(price__gte=price_filter['min_price'])
            if 'max_price' in price_filter:
                queryset = queryset.filter(price__lte=price_filter['max_price'])
        
        return queryset

    def filter_search(self, queryset, name, value):
        """Search across multiple fields."""
        return queryset.filter(
            Q(name__icontains=value) |
            Q(description__icontains=value) |
            Q(category__name__icontains=value) |
            Q(material__icontains=value)
        )
