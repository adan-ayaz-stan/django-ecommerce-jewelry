from django.core.management.base import BaseCommand
from django.db import transaction
from decimal import Decimal
from users.models import User
from products.models import Category, Product, ProductVariant, Collection
from orders.models import ShippingMethod, Coupon
from core.models import SiteConfiguration


class Command(BaseCommand):
    help = 'Populate database with sample data for testing'

    def handle(self, *args, **options):
        with transaction.atomic():
            self.stdout.write('Creating sample data...')
            
            # Create categories
            categories = self.create_categories()
            
            # Create products
            products = self.create_products(categories)
            
            # Create collections
            collections = self.create_collections(products)
            
            # Create shipping methods
            shipping_methods = self.create_shipping_methods()
            
            # Create coupons
            coupons = self.create_coupons()
            
            # Create site configuration
            site_config = self.create_site_configuration()
            
            self.stdout.write(
                self.style.SUCCESS('Successfully created sample data!')
            )

    def create_categories(self):
        self.stdout.write('Creating categories...')
        
        categories = []
        
        # Main categories
        rings_cat = Category.objects.create(
            name='Rings',
            slug='rings',
            description='Beautiful rings for every occasion',
            is_active=True
        )
        categories.append(rings_cat)
        
        necklaces_cat = Category.objects.create(
            name='Necklaces',
            slug='necklaces',
            description='Elegant necklaces and pendants',
            is_active=True
        )
        categories.append(necklaces_cat)
        
        earrings_cat = Category.objects.create(
            name='Earrings',
            slug='earrings',
            description='Stunning earrings in various styles',
            is_active=True
        )
        categories.append(earrings_cat)
        
        bracelets_cat = Category.objects.create(
            name='Bracelets',
            slug='bracelets',
            description='Stylish bracelets and bangles',
            is_active=True
        )
        categories.append(bracelets_cat)
        
        # Subcategories for rings
        engagement_rings = Category.objects.create(
            name='Engagement Rings',
            slug='engagement-rings',
            description='Perfect engagement rings for your special moment',
            parent=rings_cat,
            is_active=True
        )
        categories.append(engagement_rings)
        
        wedding_bands = Category.objects.create(
            name='Wedding Bands',
            slug='wedding-bands',
            description='Beautiful wedding bands for couples',
            parent=rings_cat,
            is_active=True
        )
        categories.append(wedding_bands)
        
        return categories

    def create_products(self, categories):
        self.stdout.write('Creating products...')
        
        products = []
        
        # Get categories
        rings_cat = Category.objects.get(slug='rings')
        engagement_rings_cat = Category.objects.get(slug='engagement-rings')
        necklaces_cat = Category.objects.get(slug='necklaces')
        earrings_cat = Category.objects.get(slug='earrings')
        
        # Sample products
        products_data = [
            {
                'name': 'Classic Solitaire Diamond Ring',
                'slug': 'classic-solitaire-diamond-ring',
                'description': 'A timeless classic featuring a brilliant round diamond in a simple setting.',
                'category': engagement_rings_cat,
                'sku': 'SR001',
                'price': Decimal('2500.00'),
                'compare_price': Decimal('2799.00'),
                'stock': 10,
                'material': 'gold',
                'weight': Decimal('3.2'),
                'is_featured': True,
                'is_active': True
            },
            {
                'name': 'Vintage Pearl Necklace',
                'slug': 'vintage-pearl-necklace',
                'description': 'Elegant cultured pearl necklace with vintage-inspired design.',
                'category': necklaces_cat,
                'sku': 'PN002',
                'price': Decimal('899.00'),
                'stock': 15,
                'material': 'silver',
                'weight': Decimal('12.5'),
                'is_featured': True,
                'is_active': True
            },
            {
                'name': 'Diamond Stud Earrings',
                'slug': 'diamond-stud-earrings',
                'description': 'Brilliant diamond stud earrings perfect for everyday wear.',
                'category': earrings_cat,
                'sku': 'DE003',
                'price': Decimal('1200.00'),
                'compare_price': Decimal('1399.00'),
                'stock': 25,
                'material': 'gold',
                'weight': Decimal('2.1'),
                'is_featured': False,
                'is_active': True
            },
            {
                'name': 'Rose Gold Wedding Band',
                'slug': 'rose-gold-wedding-band',
                'description': 'Beautiful rose gold wedding band with subtle texture.',
                'category': rings_cat,
                'sku': 'WB004',
                'price': Decimal('650.00'),
                'stock': 20,
                'material': 'gold',
                'weight': Decimal('4.8'),
                'is_featured': False,
                'is_active': True
            },
            {
                'name': 'Sapphire Halo Ring',
                'slug': 'sapphire-halo-ring',
                'description': 'Stunning blue sapphire surrounded by brilliant diamonds.',
                'category': rings_cat,
                'sku': 'SH005',
                'price': Decimal('1850.00'),
                'stock': 8,
                'material': 'platinum',
                'weight': Decimal('3.7'),
                'is_featured': True,
                'is_active': True
            },
        ]
        
        for product_data in products_data:
            product = Product.objects.create(**product_data)
            products.append(product)
            
            # Create variants for some products
            if product.sku == 'SR001':  # Solitaire ring
                ProductVariant.objects.create(
                    product=product,
                    type='size',
                    name='Size 6',
                    value='6',
                    sku_suffix='S6',
                    stock=3
                )
                ProductVariant.objects.create(
                    product=product,
                    type='size',
                    name='Size 7',
                    value='7',
                    sku_suffix='S7',
                    stock=4
                )
                ProductVariant.objects.create(
                    product=product,
                    type='size',
                    name='Size 8',
                    value='8',
                    sku_suffix='S8',
                    stock=3
                )
        
        return products

    def create_collections(self, products):
        self.stdout.write('Creating collections...')
        
        collections = []
        
        # Bridal Collection
        bridal_collection = Collection.objects.create(
            name='Bridal Collection',
            slug='bridal-collection',
            description='Perfect pieces for your special day',
            is_featured=True,
            is_active=True
        )
        
        # Add engagement rings and wedding bands to bridal collection
        bridal_products = Product.objects.filter(
            category__slug__in=['engagement-rings', 'wedding-bands']
        )
        bridal_collection.products.set(bridal_products)
        collections.append(bridal_collection)
        
        # Best Sellers Collection
        bestsellers_collection = Collection.objects.create(
            name='Best Sellers',
            slug='best-sellers',
            description='Our most popular jewelry pieces',
            is_featured=True,
            is_active=True
        )
        
        # Add featured products to bestsellers
        featured_products = Product.objects.filter(is_featured=True)
        bestsellers_collection.products.set(featured_products)
        collections.append(bestsellers_collection)
        
        return collections

    def create_shipping_methods(self):
        self.stdout.write('Creating shipping methods...')
        
        shipping_methods = []
        
        standard_shipping = ShippingMethod.objects.create(
            name='Standard Shipping',
            description='5-7 business days',
            price=Decimal('9.99'),
            estimated_delivery_days=7,
            min_order_value=Decimal('100.00'),
            is_active=True
        )
        shipping_methods.append(standard_shipping)
        
        express_shipping = ShippingMethod.objects.create(
            name='Express Shipping',
            description='2-3 business days',
            price=Decimal('19.99'),
            estimated_delivery_days=3,
            min_order_value=Decimal('200.00'),
            is_active=True
        )
        shipping_methods.append(express_shipping)
        
        overnight_shipping = ShippingMethod.objects.create(
            name='Overnight Shipping',
            description='Next business day',
            price=Decimal('39.99'),
            estimated_delivery_days=1,
            is_active=True
        )
        shipping_methods.append(overnight_shipping)
        
        return shipping_methods

    def create_coupons(self):
        self.stdout.write('Creating coupons...')
        from datetime import datetime
        from django.utils import timezone
        
        coupons = []
        
        # Percentage discount coupon
        welcome_coupon = Coupon.objects.create(
            code='WELCOME10',
            name='Welcome 10% Off',
            description='10% off your first order',
            coupon_type='PERCENTAGE',
            value=Decimal('10.00'),
            minimum_order_amount=Decimal('100.00'),
            usage_limit=100,
            valid_from=timezone.now(),
            valid_until=timezone.make_aware(datetime(2025, 12, 31)),
            is_active=True
        )
        coupons.append(welcome_coupon)
        
        # Fixed amount discount coupon
        summer_coupon = Coupon.objects.create(
            code='SUMMER50',
            name='Summer Sale $50 Off',
            description='$50 off orders over $300',
            coupon_type='FIXED_AMOUNT',
            value=Decimal('50.00'),
            minimum_order_amount=Decimal('300.00'),
            usage_limit=50,
            valid_from=timezone.make_aware(datetime(2025, 6, 1)),
            valid_until=timezone.make_aware(datetime(2025, 8, 31)),
            is_active=True
        )
        coupons.append(summer_coupon)
        
        # Free shipping coupon
        freeship_coupon = Coupon.objects.create(
            code='FREESHIP',
            name='Free Shipping',
            description='Free shipping on any order',
            coupon_type='FREE_SHIPPING',
            value=Decimal('0.00'),
            minimum_order_amount=Decimal('0.00'),
            usage_limit=500,
            valid_from=timezone.now(),
            valid_until=timezone.make_aware(datetime(2025, 12, 31)),
            is_active=True
        )
        coupons.append(freeship_coupon)
        
        return coupons

    def create_site_configuration(self):
        self.stdout.write('Creating site configuration...')
        
        site_config = SiteConfiguration.objects.create(
            site_name='Elegant Jewelry Store',
            site_description='Discover beautiful, handcrafted jewelry for every occasion',
            contact_email='contact@jewelrystore.com',
            contact_phone='+1 (555) 123-4567',
            address='123 Jewelry Lane, Diamond City, DC 12345',
            business_hours='Monday-Friday: 9AM-8PM, Saturday: 10AM-6PM, Sunday: 12PM-5PM',
            meta_keywords='jewelry, rings, necklaces, earrings, bracelets, engagement rings, wedding bands',
            meta_description='Shop our collection of fine jewelry including rings, necklaces, earrings, and bracelets. Free shipping on orders over $100.',
            facebook_url='https://facebook.com/elegantjewelrystore',
            instagram_url='https://instagram.com/elegantjewelrystore',
            enable_reviews=True,
            enable_wishlist=True,
            enable_guest_checkout=True,
            require_account_verification=False
        )
        
        return site_config
