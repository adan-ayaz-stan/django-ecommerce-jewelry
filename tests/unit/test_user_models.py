"""
Unit tests for users app models.
"""
import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from apps.users.models import Profile

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    """Test cases for User model."""
    
    def test_create_user(self):
        """Test creating a user with email and password."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        
        assert user.email == 'test@example.com'
        assert user.first_name == 'Test'
        assert user.last_name == 'User'
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
        assert user.check_password('testpass123')
    
    def test_create_superuser(self):
        """Test creating a superuser."""
        admin_user = User.objects.create_superuser(
            email='admin@example.com',
            password='adminpass123'
        )
        
        assert admin_user.email == 'admin@example.com'
        assert admin_user.is_active is True
        assert admin_user.is_staff is True
        assert admin_user.is_superuser is True
        assert admin_user.check_password('adminpass123')
    
    def test_user_str_representation(self):
        """Test user string representation."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        
        assert str(user) == 'test@example.com'
    
    def test_user_get_full_name(self):
        """Test getting user's full name."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        
        assert user.get_full_name() == 'Test User'
    
    def test_user_get_short_name(self):
        """Test getting user's short name."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        
        assert user.get_short_name() == 'Test'
    
    def test_email_unique_constraint(self):
        """Test that email addresses are unique."""
        User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                email='test@example.com',
                password='testpass456'
            )
    
    def test_email_normalization(self):
        """Test that email addresses are normalized."""
        user = User.objects.create_user(
            email='Test@EXAMPLE.COM',
            password='testpass123'
        )
        
        assert user.email == 'test@example.com'
    
    def test_create_user_without_email(self):
        """Test creating user without email raises ValueError."""
        with pytest.raises(ValueError, match="The Email field must be set"):
            User.objects.create_user(
                email='',
                password='testpass123'
            )
    
    def test_create_superuser_without_is_staff(self):
        """Test creating superuser without is_staff=True raises ValueError."""
        with pytest.raises(ValueError, match="Superuser must have is_staff=True"):
            User.objects.create_superuser(
                email='admin@example.com',
                password='adminpass123',
                is_staff=False
            )
    
    def test_create_superuser_without_is_superuser(self):
        """Test creating superuser without is_superuser=True raises ValueError."""
        with pytest.raises(ValueError, match="Superuser must have is_superuser=True"):
            User.objects.create_superuser(
                email='admin@example.com',
                password='adminpass123',
                is_superuser=False
            )


@pytest.mark.django_db
class TestProfileModel:
    """Test cases for Profile model."""
    
    def test_profile_created_on_user_creation(self, user):
        """Test that a profile is automatically created when a user is created."""
        assert hasattr(user, 'profile')
        assert isinstance(user.profile, Profile)
    
    def test_profile_str_representation(self, user):
        """Test profile string representation."""
        assert str(user.profile) == f"Profile for {user.email}"
    
    def test_profile_phone_number_optional(self, user):
        """Test that phone number is optional."""
        assert user.profile.phone_number == ""
    
    def test_profile_date_of_birth_optional(self, user):
        """Test that date of birth is optional."""
        assert user.profile.date_of_birth is None
    
    def test_profile_gender_choices(self, user):
        """Test profile gender choices."""
        valid_choices = ['M', 'F', 'O']
        
        for choice in valid_choices:
            user.profile.gender = choice
            user.profile.save()
            assert user.profile.gender == choice
    
    def test_profile_update(self, user):
        """Test updating profile information."""
        profile = user.profile
        profile.phone_number = '+1234567890'
        profile.bio = 'Test bio'
        profile.gender = 'M'
        profile.save()
        
        # Refresh from database
        profile.refresh_from_db()
        
        assert profile.phone_number == '+1234567890'
        assert profile.bio == 'Test bio'
        assert profile.gender == 'M'
