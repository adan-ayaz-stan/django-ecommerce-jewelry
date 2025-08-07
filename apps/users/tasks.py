"""
Celery tasks for the users app.
"""
import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


@shared_task(bind=True, retry_backoff=60, max_retries=3)
def send_welcome_email(self, user_id):
    """
    Send welcome email to newly registered user.
    
    Args:
        user_id: ID of the user to send welcome email to
    """
    try:
        user = User.objects.get(id=user_id)
        
        subject = f'Welcome to {settings.SITE_NAME}!'
        
        # Render HTML email
        html_message = render_to_string('users/welcome_email.html', {
            'user': user,
            'site_name': settings.SITE_NAME,
            'site_url': settings.SITE_URL,
        })
        
        # Create plain text version
        plain_message = render_to_string('users/welcome_email.txt', {
            'user': user,
            'site_name': settings.SITE_NAME,
            'site_url': settings.SITE_URL,
        })
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Welcome email sent successfully to {user.email}")
        return f"Welcome email sent to {user.email}"
        
    except User.DoesNotExist:
        logger.error(f"User with ID {user_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to send welcome email to user {user_id}: {exc}")
        # Retry the task
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=60, max_retries=3)
def send_verification_email(self, user_id, verification_token):
    """
    Send email verification email to user.
    
    Args:
        user_id: ID of the user to send verification email to
        verification_token: Email verification token
    """
    try:
        user = User.objects.get(id=user_id)
        
        subject = f'Verify your email address - {settings.SITE_NAME}'
        
        verification_url = f"{settings.SITE_URL}/api/v1/users/verify-email/?token={verification_token}"
        
        # Render HTML email
        html_message = render_to_string('users/verification_email.html', {
            'user': user,
            'site_name': settings.SITE_NAME,
            'verification_url': verification_url,
        })
        
        # Create plain text version
        plain_message = render_to_string('users/verification_email.txt', {
            'user': user,
            'site_name': settings.SITE_NAME,
            'verification_url': verification_url,
        })
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Verification email sent successfully to {user.email}")
        return f"Verification email sent to {user.email}"
        
    except User.DoesNotExist:
        logger.error(f"User with ID {user_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to send verification email to user {user_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=60, max_retries=3)
def send_password_reset_email(self, user_id, reset_token):
    """
    Send password reset email to user.
    
    Args:
        user_id: ID of the user to send password reset email to
        reset_token: Password reset token
    """
    try:
        user = User.objects.get(id=user_id)
        
        subject = f'Reset your password - {settings.SITE_NAME}'
        
        reset_url = f"{settings.FRONTEND_URL}/reset-password/?token={reset_token}"
        
        # Render HTML email
        html_message = render_to_string('users/password_reset_email.html', {
            'user': user,
            'site_name': settings.SITE_NAME,
            'reset_url': reset_url,
        })
        
        # Create plain text version
        plain_message = render_to_string('users/password_reset_email.txt', {
            'user': user,
            'site_name': settings.SITE_NAME,
            'reset_url': reset_url,
        })
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Password reset email sent successfully to {user.email}")
        return f"Password reset email sent to {user.email}"
        
    except User.DoesNotExist:
        logger.error(f"User with ID {user_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to send password reset email to user {user_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True)
def cleanup_expired_tokens(self):
    """
    Clean up expired verification and reset tokens.
    This task should be run periodically.
    """
    try:
        from django.utils import timezone
        from datetime import timedelta
        
        # This would depend on how you implement token storage
        # For now, this is a placeholder for token cleanup logic
        
        cutoff_time = timezone.now() - timedelta(hours=24)
        
        # Example cleanup logic (adapt based on your token storage)
        # ExpiredToken.objects.filter(created_at__lt=cutoff_time).delete()
        
        logger.info("Token cleanup completed successfully")
        return "Token cleanup completed"
        
    except Exception as exc:
        logger.error(f"Token cleanup failed: {exc}")
        raise


@shared_task
def send_bulk_email(subject, message, recipient_list):
    """
    Send bulk email to multiple recipients.
    
    Args:
        subject: Email subject
        message: Email message
        recipient_list: List of email addresses
    """
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            fail_silently=False,
        )
        
        logger.info(f"Bulk email sent to {len(recipient_list)} recipients")
        return f"Bulk email sent to {len(recipient_list)} recipients"
        
    except Exception as exc:
        logger.error(f"Failed to send bulk email: {exc}")
        raise
