"""
Unit tests for users app views.
"""
import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from unittest.mock import patch

User = get_user_model()


@pytest.mark.django_db
class TestUserRegistration:
    """Test cases for user registration."""
    
    def test_user_registration_success(self, api_client, user_data):
        """Test successful user registration."""
        url = reverse('users:register')
        
        with patch('apps.users.tasks.send_welcome_email.delay') as mock_welcome, \
             patch('apps.users.tasks.send_verification_email.delay') as mock_verify:
            
            response = api_client.post(url, user_data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'user' in response.data
        assert 'tokens' in response.data
        assert response.data['user']['email'] == user_data['email']
        
        # Verify user was created in database
        user = User.objects.get(email=user_data['email'])
        assert user.first_name == user_data['first_name']
        assert user.last_name == user_data['last_name']
        
        # Verify Celery tasks were called
        mock_welcome.assert_called_once()
        mock_verify.assert_called_once()
    
    def test_user_registration_invalid_email(self, api_client, user_data):
        """Test user registration with invalid email."""
        user_data['email'] = 'invalid-email'
        url = reverse('users:register')
        
        response = api_client.post(url, user_data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_user_registration_password_mismatch(self, api_client, user_data):
        """Test user registration with password mismatch."""
        user_data['password_confirm'] = 'different_password'
        url = reverse('users:register')
        
        response = api_client.post(url, user_data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'password_confirm' in response.data
    
    def test_user_registration_existing_email(self, api_client, user_data, user):
        """Test user registration with existing email."""
        user_data['email'] = user.email
        url = reverse('users:register')
        
        response = api_client.post(url, user_data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data


@pytest.mark.django_db
class TestUserLogin:
    """Test cases for user login."""
    
    def test_user_login_success(self, api_client, user):
        """Test successful user login."""
        user.set_password('testpassword123')
        user.save()
        
        url = reverse('token_obtain_pair')
        login_data = {
            'email': user.email,
            'password': 'testpassword123'
        }
        
        response = api_client.post(url, login_data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
    
    def test_user_login_invalid_credentials(self, api_client, user):
        """Test user login with invalid credentials."""
        url = reverse('token_obtain_pair')
        login_data = {
            'email': user.email,
            'password': 'wrongpassword'
        }
        
        response = api_client.post(url, login_data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_user_login_inactive_user(self, api_client, user):
        """Test login with inactive user."""
        user.set_password('testpassword123')
        user.is_active = False
        user.save()
        
        url = reverse('token_obtain_pair')
        login_data = {
            'email': user.email,
            'password': 'testpassword123'
        }
        
        response = api_client.post(url, login_data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestPasswordReset:
    """Test cases for password reset functionality."""
    
    def test_password_reset_request_success(self, api_client, user):
        """Test successful password reset request."""
        url = reverse('users:password-reset-request')
        data = {'email': user.email}
        
        with patch('apps.users.tasks.send_password_reset_email.delay') as mock_task:
            response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'message' in response.data
        mock_task.assert_called_once()
    
    def test_password_reset_request_nonexistent_email(self, api_client):
        """Test password reset request with nonexistent email."""
        url = reverse('users:password-reset-request')
        data = {'email': 'nonexistent@example.com'}
        
        response = api_client.post(url, data, format='json')
        
        # Should still return success to not reveal email existence
        assert response.status_code == status.HTTP_200_OK
        assert 'message' in response.data
    
    def test_password_reset_confirm_success(self, api_client, user):
        """Test successful password reset confirmation."""
        # Generate token and uid
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        url = reverse('users:password-reset-confirm')
        data = {
            'uid': uid,
            'token': token,
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'NewPassword123!'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify password was changed
        user.refresh_from_db()
        assert user.check_password('NewPassword123!')
    
    def test_password_reset_confirm_invalid_token(self, api_client, user):
        """Test password reset confirmation with invalid token."""
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        url = reverse('users:password-reset-confirm')
        data = {
            'uid': uid,
            'token': 'invalid-token',
            'new_password': 'NewPassword123!',
            'new_password_confirm': 'NewPassword123!'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserProfile:
    """Test cases for user profile functionality."""
    
    def test_get_profile_authenticated(self, authenticated_client, user):
        """Test getting user profile when authenticated."""
        url = reverse('users:profile')
        
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == user.email
    
    def test_get_profile_unauthenticated(self, api_client):
        """Test getting user profile when not authenticated."""
        url = reverse('users:profile')
        
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_update_profile_success(self, authenticated_client, user):
        """Test updating user profile."""
        url = reverse('users:profile')
        data = {
            'first_name': 'Updated',
            'last_name': 'Name'
        }
        
        response = authenticated_client.put(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify changes were saved
        user.refresh_from_db()
        assert user.first_name == 'Updated'
        assert user.last_name == 'Name'


@pytest.mark.django_db
class TestEmailVerification:
    """Test cases for email verification functionality."""
    
    def test_verify_email_success(self, api_client, user):
        """Test successful email verification."""
        user.is_active = False
        user.save()
        
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        url = reverse('users:verify-email')
        data = {
            'uid': uid,
            'token': token
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify user is now active
        user.refresh_from_db()
        assert user.is_active is True
    
    def test_verify_email_invalid_token(self, api_client, user):
        """Test email verification with invalid token."""
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        url = reverse('users:verify-email')
        data = {
            'uid': uid,
            'token': 'invalid-token'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_resend_verification_email(self, api_client, user):
        """Test resending verification email."""
        url = reverse('users:resend-verification')
        data = {'email': user.email}
        
        with patch('apps.users.tasks.send_verification_email.delay') as mock_task:
            response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        mock_task.assert_called_once()
