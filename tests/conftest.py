"""
Test fixtures and utilities.
"""
import pytest
from django.contrib.auth import get_user_model
from mixer.backend.django import mixer
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from apps.products.models import Product, Category, ProductImage
from apps.orders.models import Order, OrderItem, Payment
from apps.cart.models import Cart, CartItem

User = get_user_model()


@pytest.fixture
def api_client():
    """Return a Django REST Framework API client."""
    return APIClient()


@pytest.fixture
def user():
    """Create a test user."""
    return mixer.blend(User, 
        email='test@example.com',
        username='testuser',
        first_name='Test',
        last_name='User',
        is_active=True
    )


@pytest.fixture  
def admin_user():
    """Create an admin test user."""
    return mixer.blend(User,
        email='admin@example.com',
        username='admin',
        first_name='Admin',
        last_name='User',
        is_staff=True,
        is_superuser=True,
        is_active=True
    )


@pytest.fixture
def authenticated_client(api_client, user):
    """Return an API client with authenticated user."""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def admin_client(api_client, admin_user):
    """Return an API client with authenticated admin user."""
    refresh = RefreshToken.for_user(admin_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def category():
    """Create a test product category."""
    return mixer.blend(Category,
        name='Test Category',
        description='Test category description',
        is_active=True
    )


@pytest.fixture
def product(category):
    """Create a test product."""
    return mixer.blend(Product,
        name='Test Product',
        description='Test product description',
        price=99.99,
        category=category,
        stock=10,
        sku='TEST-001',
        is_active=True
    )


@pytest.fixture
def product_image(product):
    """Create a test product image."""
    return mixer.blend(ProductImage,
        product=product,
        image='test_image.jpg',
        alt_text='Test image',
        is_main=True
    )


@pytest.fixture
def cart(user):
    """Create a test cart."""
    return mixer.blend(Cart,
        user=user,
        session_key='test-session-key'
    )


@pytest.fixture
def cart_item(cart, product):
    """Create a test cart item."""
    return mixer.blend(CartItem,
        cart=cart,
        product=product,
        quantity=2
    )


@pytest.fixture
def order(user):
    """Create a test order."""
    return mixer.blend(Order,
        user=user,
        status='pending',
        payment_status='pending',
        total=199.98,
        shipping_cost=10.00,
        tax_amount=15.00
    )


@pytest.fixture
def order_item(order, product):
    """Create a test order item."""
    return mixer.blend(OrderItem,
        order=order,
        product=product,
        quantity=2,
        price=product.price
    )


@pytest.fixture
def payment(order):
    """Create a test payment."""
    return mixer.blend(Payment,
        order=order,
        amount=order.total,
        currency='USD',
        status='pending',
        payment_method='card',
        stripe_payment_intent_id='pi_test_123'
    )


@pytest.fixture
def mock_stripe_payment_intent():
    """Mock Stripe payment intent object."""
    return {
        'id': 'pi_test_123',
        'amount': 19998,  # $199.98 in cents
        'currency': 'usd',
        'status': 'succeeded',
        'client_secret': 'pi_test_123_secret_123'
    }


# Test data fixtures
@pytest.fixture
def user_data():
    """Return user registration data."""
    return {
        'email': 'newuser@example.com',
        'password': 'TestPassword123!',
        'password_confirm': 'TestPassword123!',
        'first_name': 'New',
        'last_name': 'User',
        'username': 'newuser'
    }


@pytest.fixture
def login_data():
    """Return user login data."""
    return {
        'email': 'test@example.com',
        'password': 'testpassword123'
    }


@pytest.fixture
def product_data(category):
    """Return product creation data."""
    return {
        'name': 'New Product',
        'description': 'New product description',
        'price': '149.99',
        'category': category.id,
        'stock': 5,
        'sku': 'NEW-001'
    }


@pytest.fixture
def order_data(user, product):
    """Return order creation data."""
    return {
        'user': user.id,
        'items': [
            {
                'product': product.id,
                'quantity': 1,
                'price': str(product.price)
            }
        ],
        'shipping_address': {
            'address_line_1': '123 Test St',
            'city': 'Test City',
            'state': 'TC',
            'postal_code': '12345',
            'country': 'US'
        }
    }


# Celery testing fixtures
@pytest.fixture
def celery_eager():
    """Configure Celery to run tasks synchronously for testing."""
    from django.conf import settings
    original_eager = settings.CELERY_TASK_ALWAYS_EAGER
    settings.CELERY_TASK_ALWAYS_EAGER = True
    yield
    settings.CELERY_TASK_ALWAYS_EAGER = original_eager


@pytest.fixture
def mock_send_mail(monkeypatch):
    """Mock Django send_mail function."""
    def mock_send(subject, message, from_email, recipient_list, **kwargs):
        return True
    
    monkeypatch.setattr('django.core.mail.send_mail', mock_send)
    return mock_send
