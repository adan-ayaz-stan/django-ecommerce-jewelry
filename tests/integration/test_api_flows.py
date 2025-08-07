"""
Integration tests for API endpoints.
"""
import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from unittest.mock import patch

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.integration
class TestUserRegistrationFlow:
    """Test complete user registration flow."""
    
    def test_complete_registration_flow(self, api_client, user_data):
        """Test complete user registration and verification flow."""
        # Step 1: Register user
        register_url = reverse('users:register')
        
        with patch('apps.users.tasks.send_welcome_email.delay') as mock_welcome, \
             patch('apps.users.tasks.send_verification_email.delay') as mock_verify:
            
            response = api_client.post(register_url, user_data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        
        # Verify user exists in database
        user = User.objects.get(email=user_data['email'])
        assert user.email == user_data['email']
        
        # Step 2: Verify email verification was queued
        mock_welcome.assert_called_once_with(user.id)
        mock_verify.assert_called_once()
        
        # Step 3: Get JWT tokens and test authentication
        tokens = response.data['tokens']
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {tokens["access"]}')
        
        # Step 4: Test authenticated endpoint
        profile_url = reverse('users:profile')
        profile_response = api_client.get(profile_url)
        
        assert profile_response.status_code == status.HTTP_200_OK
        assert profile_response.data['email'] == user.email


@pytest.mark.django_db
@pytest.mark.integration  
class TestPasswordResetFlow:
    """Test complete password reset flow."""
    
    def test_complete_password_reset_flow(self, api_client, user):
        """Test complete password reset flow."""
        user.set_password('oldpassword123')
        user.save()
        
        # Step 1: Request password reset
        reset_request_url = reverse('users:password-reset-request')
        
        with patch('apps.users.tasks.send_password_reset_email.delay') as mock_email:
            response = api_client.post(
                reset_request_url, 
                {'email': user.email}, 
                format='json'
            )
        
        assert response.status_code == status.HTTP_200_OK
        mock_email.assert_called_once()
        
        # Step 2: Simulate password reset confirmation
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        reset_confirm_url = reverse('users:password-reset-confirm')
        reset_data = {
            'uid': uid,
            'token': token,
            'new_password': 'newpassword123',
            'new_password_confirm': 'newpassword123'
        }
        
        response = api_client.post(reset_confirm_url, reset_data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        # Step 3: Verify password was changed by attempting login
        user.refresh_from_db()
        assert user.check_password('newpassword123')
        
        # Step 4: Test login with new password
        login_url = reverse('token_obtain_pair')
        login_response = api_client.post(
            login_url,
            {'email': user.email, 'password': 'newpassword123'},
            format='json'
        )
        
        assert login_response.status_code == status.HTTP_200_OK
        assert 'access' in login_response.data


@pytest.mark.django_db
@pytest.mark.integration
class TestOrderFlow:
    """Test complete order creation and processing flow."""
    
    def test_complete_order_flow(self, authenticated_client, user, product, category):
        """Test complete order creation flow."""
        # Step 1: Add item to cart
        cart_url = reverse('cart:add-item')
        cart_data = {
            'product_id': product.id,
            'quantity': 2
        }
        
        response = authenticated_client.post(cart_url, cart_data, format='json')
        assert response.status_code == status.HTTP_200_OK
        
        # Step 2: Get cart contents
        cart_list_url = reverse('cart:list')
        cart_response = authenticated_client.get(cart_list_url)
        assert cart_response.status_code == status.HTTP_200_OK
        assert len(cart_response.data['items']) == 1
        
        # Step 3: Create order from cart
        order_url = reverse('orders:create')
        order_data = {
            'shipping_address': {
                'address_line_1': '123 Test St',
                'city': 'Test City', 
                'state': 'TC',
                'postal_code': '12345',
                'country': 'US'
            }
        }
        
        with patch('apps.orders.tasks.send_order_confirmation_email.delay') as mock_email:
            order_response = authenticated_client.post(order_url, order_data, format='json')
        
        assert order_response.status_code == status.HTTP_201_CREATED
        order_id = order_response.data['id']
        
        # Verify email task was queued
        mock_email.assert_called_once_with(order_id)
        
        # Step 4: Get order details
        order_detail_url = reverse('orders:detail', kwargs={'pk': order_id})
        detail_response = authenticated_client.get(order_detail_url)
        
        assert detail_response.status_code == status.HTTP_200_OK
        assert detail_response.data['status'] == 'pending'


@pytest.mark.django_db
@pytest.mark.integration
class TestPaymentFlow:
    """Test payment processing integration."""
    
    def test_stripe_payment_intent_creation(self, order, payment):
        """Test Stripe payment intent creation."""
        from apps.orders.services import StripeService
        
        stripe_service = StripeService()
        
        # Mock Stripe API call
        with patch('stripe.PaymentIntent.create') as mock_create:
            mock_create.return_value = {
                'id': 'pi_test_123',
                'client_secret': 'pi_test_123_secret',
                'amount': int(order.total * 100),
                'currency': 'usd',
                'status': 'requires_payment_method'
            }
            
            result = stripe_service.create_payment_intent(
                amount=order.total,
                currency='USD',
                order_id=str(order.id)
            )
        
        assert result['id'] == 'pi_test_123'
        assert result['amount'] == int(order.total * 100)
        mock_create.assert_called_once()
    
    def test_payment_webhook_processing(self, order, payment):
        """Test Stripe webhook processing."""
        from apps.orders.services import StripeService
        
        stripe_service = StripeService()
        
        # Mock webhook event
        webhook_event = {
            'type': 'payment_intent.succeeded',
            'data': {
                'object': {
                    'id': payment.stripe_payment_intent_id,
                    'amount': int(payment.amount * 100),
                    'currency': 'usd',
                    'status': 'succeeded'
                }
            }
        }
        
        with patch('apps.orders.tasks.process_payment_confirmation.delay') as mock_task:
            result = stripe_service.handle_webhook_event(webhook_event)
        
        assert result is True
        payment.refresh_from_db()
        assert payment.status == 'completed'
        mock_task.assert_called_once()


@pytest.mark.django_db
@pytest.mark.integration
class TestAPIDocumentation:
    """Test API documentation endpoints."""
    
    def test_api_schema_endpoint(self, api_client):
        """Test API schema endpoint is accessible."""
        url = reverse('schema')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response['content-type'] == 'application/vnd.oai.openapi'
    
    def test_swagger_ui_endpoint(self, api_client):
        """Test Swagger UI endpoint is accessible."""
        url = reverse('swagger-ui')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'text/html' in response['content-type']
    
    def test_redoc_endpoint(self, api_client):
        """Test ReDoc endpoint is accessible."""
        url = reverse('redoc')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'text/html' in response['content-type']


@pytest.mark.django_db
@pytest.mark.integration
class TestProductCatalog:
    """Test product catalog integration."""
    
    def test_product_list_filtering(self, api_client, product, category):
        """Test product list with filtering."""
        url = reverse('products:list')
        
        # Test category filtering
        response = api_client.get(url, {'category': category.id})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1
        
        # Test price filtering
        response = api_client.get(url, {'min_price': 50, 'max_price': 150})
        assert response.status_code == status.HTTP_200_OK
        
        # Test search
        response = api_client.get(url, {'search': product.name})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1
    
    def test_product_detail_with_images(self, api_client, product, product_image):
        """Test product detail endpoint with images."""
        url = reverse('products:detail', kwargs={'pk': product.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == product.name
        assert len(response.data['images']) >= 1


@pytest.mark.django_db
@pytest.mark.integration
class TestUserPermissions:
    """Test user permissions and access control."""
    
    def test_admin_only_endpoints(self, admin_client, api_client, user):
        """Test endpoints that require admin access."""
        # Admin endpoints should work for admin users
        url = reverse('admin:index')
        
        # Test with regular user - should fail
        api_client.force_authenticate(user=user)
        response = api_client.get('/admin/')
        assert response.status_code in [status.HTTP_302_FOUND, status.HTTP_403_FORBIDDEN]
        
        # Test with admin user - should work
        from django.test import Client
        client = Client()
        admin_user = admin_client._force_user
        admin_user.set_password('testpass123')
        admin_user.save()
        
        client.login(username=admin_user.email, password='testpass123')
        response = client.get('/admin/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_user_can_only_access_own_data(self, api_client, user):
        """Test that users can only access their own data."""
        # Create another user
        other_user = User.objects.create_user(
            email='other@example.com',
            password='testpass123'
        )
        
        # Authenticate as first user
        api_client.force_authenticate(user=user)
        
        # Try to access other user's profile (should fail)
        url = reverse('users:detail', kwargs={'pk': other_user.id})
        response = api_client.get(url)
        
        # Should either be forbidden or not found (depending on implementation)
        assert response.status_code in [
            status.HTTP_403_FORBIDDEN, 
            status.HTTP_404_NOT_FOUND
        ]
