"""
Unit tests for Celery tasks.
"""
import pytest
from unittest.mock import patch, MagicMock
from django.core import mail
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from apps.users.tasks import (
    send_welcome_email, 
    send_verification_email, 
    send_password_reset_email
)
from apps.orders.tasks import (
    send_order_confirmation_email,
    update_inventory_after_order,
    process_payment_confirmation
)
from apps.core.tasks import health_check

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.celery
class TestUserTasks:
    """Test cases for user-related Celery tasks."""
    
    def test_send_welcome_email_success(self, user, celery_eager, mock_send_mail):
        """Test successful welcome email sending."""
        result = send_welcome_email.delay(user.id)
        
        assert result.successful()
        assert f"Welcome email sent to {user.email}" in result.result
    
    def test_send_welcome_email_user_not_found(self, celery_eager):
        """Test welcome email task with non-existent user."""
        with pytest.raises(User.DoesNotExist):
            send_welcome_email.delay(99999)
    
    def test_send_verification_email_success(self, user, celery_eager, mock_send_mail):
        """Test successful verification email sending."""
        token = default_token_generator.make_token(user)
        result = send_verification_email.delay(user.id, token)
        
        assert result.successful()
        assert f"Verification email sent to {user.email}" in result.result
    
    def test_send_password_reset_email_success(self, user, celery_eager, mock_send_mail):
        """Test successful password reset email sending."""
        token = default_token_generator.make_token(user)
        result = send_password_reset_email.delay(user.id, token)
        
        assert result.successful()
        assert f"Password reset email sent to {user.email}" in result.result
    
    @patch('apps.users.tasks.send_mail')
    def test_send_welcome_email_failure_retry(self, mock_send_mail, user, celery_eager):
        """Test welcome email task retries on failure."""
        mock_send_mail.side_effect = Exception("SMTP Error")
        
        with pytest.raises(Exception):
            send_welcome_email.delay(user.id)
    
    def test_send_bulk_email(self, celery_eager, mock_send_mail):
        """Test sending bulk email."""
        from apps.users.tasks import send_bulk_email
        
        subject = "Test Subject"
        message = "Test Message"
        recipients = ["test1@example.com", "test2@example.com"]
        
        result = send_bulk_email.delay(subject, message, recipients)
        
        assert result.successful()
        assert f"Bulk email sent to {len(recipients)} recipients" in result.result


@pytest.mark.django_db
@pytest.mark.celery
class TestOrderTasks:
    """Test cases for order-related Celery tasks."""
    
    def test_send_order_confirmation_email_success(self, order, order_item, celery_eager, mock_send_mail):
        """Test successful order confirmation email sending."""
        result = send_order_confirmation_email.delay(order.id)
        
        assert result.successful()
        assert f"Order confirmation sent for {order.order_number}" in result.result
    
    def test_send_order_confirmation_email_order_not_found(self, celery_eager):
        """Test order confirmation email with non-existent order."""
        from apps.orders.models import Order
        
        with pytest.raises(Order.DoesNotExist):
            send_order_confirmation_email.delay(99999)
    
    def test_update_inventory_after_order_success(self, order, order_item, product, celery_eager):
        """Test successful inventory update after order."""
        initial_stock = product.stock
        result = update_inventory_after_order.delay(order.id)
        
        assert result.successful()
        
        # Verify stock was reduced
        product.refresh_from_db()
        expected_stock = initial_stock - order_item.quantity
        assert product.stock == expected_stock
    
    def test_update_inventory_insufficient_stock(self, order, order_item, product, celery_eager):
        """Test inventory update when insufficient stock available."""
        # Set stock lower than order quantity
        product.stock = order_item.quantity - 1
        product.save()
        
        result = update_inventory_after_order.delay(order.id)
        
        # Task should complete but log warning about insufficient stock
        assert result.successful()
    
    def test_process_payment_confirmation_success(self, order, payment, celery_eager):
        """Test successful payment confirmation processing."""
        payment.status = 'completed'
        payment.save()
        
        with patch('apps.orders.tasks.send_order_status_update_email.delay') as mock_email, \
             patch('apps.orders.tasks.update_inventory_after_order.delay') as mock_inventory:
            
            result = process_payment_confirmation.delay(payment.id)
        
        assert result.successful()
        assert f"Payment processed for order {order.order_number}" in result.result
        
        # Verify order status was updated
        order.refresh_from_db()
        assert order.status == 'processing'
        assert order.payment_status == 'paid'
        
        # Verify subtasks were called
        mock_email.assert_called_once()
        mock_inventory.assert_called_once()
    
    def test_cleanup_abandoned_carts(self, celery_eager):
        """Test cleanup of abandoned carts."""
        from apps.orders.tasks import cleanup_abandoned_carts
        
        result = cleanup_abandoned_carts.delay()
        
        assert result.successful()
        assert "Cleaned up" in result.result
    
    def test_generate_sales_report(self, celery_eager):
        """Test sales report generation."""
        from apps.orders.tasks import generate_sales_report
        
        result = generate_sales_report.delay()
        
        assert result.successful()
        assert isinstance(result.result, dict)
        assert 'date' in result.result
        assert 'total_orders' in result.result
        assert 'total_revenue' in result.result
    
    def test_check_low_inventory(self, product, celery_eager, mock_send_mail):
        """Test low inventory check."""
        from apps.orders.tasks import check_low_inventory
        
        # Set product stock to low level
        product.stock = 5  # Assuming LOW_STOCK_THRESHOLD is 10
        product.save()
        
        result = check_low_inventory.delay()
        
        assert result.successful()


@pytest.mark.celery
class TestCoreTasks:
    """Test cases for core Celery tasks."""
    
    def test_health_check_success(self, celery_eager):
        """Test successful health check."""
        result = health_check.delay()
        
        assert result.successful()
        assert isinstance(result.result, dict)
        assert 'timestamp' in result.result
        assert 'checks' in result.result
        assert 'status' in result.result
    
    def test_database_backup(self, celery_eager):
        """Test database backup task."""
        from apps.core.tasks import database_backup
        
        result = database_backup.delay()
        
        assert result.successful()
        assert "Database backup created" in result.result
    
    def test_cleanup_logs(self, celery_eager):
        """Test log cleanup task."""
        from apps.core.tasks import cleanup_logs
        
        result = cleanup_logs.delay()
        
        assert result.successful()
    
    def test_send_system_notification(self, celery_eager, mock_send_mail):
        """Test system notification sending."""
        from apps.core.tasks import send_system_notification
        
        message = "Test system notification"
        level = "warning"
        
        result = send_system_notification.delay(message, level)
        
        assert result.successful()
        assert f"System notification sent: {message}" in result.result
    
    def test_periodic_maintenance(self, celery_eager):
        """Test periodic maintenance task."""
        from apps.core.tasks import periodic_maintenance
        
        result = periodic_maintenance.delay()
        
        assert result.successful()
        assert isinstance(result.result, dict)
        assert 'timestamp' in result.result
        assert 'completed_tasks' in result.result


@pytest.mark.celery
class TestCeleryConfiguration:
    """Test Celery configuration and setup."""
    
    def test_celery_app_exists(self):
        """Test that Celery app is properly configured."""
        from jewelry_store.celery import app
        
        assert app is not None
        assert app.main == 'jewelry_store'
    
    def test_task_routes_configured(self):
        """Test that task routes are properly configured."""
        from jewelry_store.celery import app
        
        routes = app.conf.task_routes
        assert routes is not None
        assert 'users.tasks.*' in routes
        assert 'orders.tasks.*' in routes
        assert 'core.tasks.*' in routes
    
    def test_celery_settings(self):
        """Test Celery settings configuration."""
        from jewelry_store.celery import app
        
        # Test broker and result backend
        assert app.conf.broker_url is not None
        assert app.conf.result_backend is not None
        
        # Test serialization settings
        assert app.conf.task_serializer == 'json'
        assert app.conf.result_serializer == 'json'
        assert 'json' in app.conf.accept_content
