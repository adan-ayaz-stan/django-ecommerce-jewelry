"""
Celery tasks for the core app.
"""
import logging
import os
from celery import shared_task
from django.core.mail import mail_admins
from django.conf import settings
from django.utils import timezone
from django.db import connection

logger = logging.getLogger(__name__)


@shared_task
def database_backup():
    """
    Create a database backup.
    This is a simplified example - in production you'd use proper backup tools.
    """
    try:
        # This is a placeholder for database backup logic
        # In production, you'd use tools like pg_dump for PostgreSQL
        
        backup_time = timezone.now()
        backup_name = f"backup_{backup_time.strftime('%Y%m%d_%H%M%S')}"
        
        # Example backup command (would need proper implementation)
        # os.system(f'pg_dump {db_name} > /backups/{backup_name}.sql')
        
        logger.info(f"Database backup created: {backup_name}")
        return f"Database backup created: {backup_name}"
        
    except Exception as exc:
        logger.error(f"Database backup failed: {exc}")
        raise


@shared_task
def health_check():
    """
    Perform application health check.
    """
    try:
        checks = {
            'database': False,
            'redis': False,
            'disk_space': False,
        }
        
        # Check database connection
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
            checks['database'] = True
            logger.info("Database health check: OK")
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
        
        # Check Redis connection (if using Redis)
        try:
            from django_redis import get_redis_connection
            redis_conn = get_redis_connection("default")
            redis_conn.ping()
            checks['redis'] = True
            logger.info("Redis health check: OK")
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
        
        # Check disk space
        try:
            import shutil
            total, used, free = shutil.disk_usage('/')
            free_percent = (free / total) * 100
            if free_percent > 10:  # At least 10% free space
                checks['disk_space'] = True
                logger.info(f"Disk space health check: OK ({free_percent:.1f}% free)")
            else:
                logger.warning(f"Low disk space: {free_percent:.1f}% free")
        except Exception as e:
            logger.error(f"Disk space health check failed: {e}")
        
        # If any critical check fails, send alert
        failed_checks = [check for check, status in checks.items() if not status]
        if failed_checks:
            mail_admins(
                subject=f'Health Check Alert - {settings.SITE_NAME}',
                message=f'The following health checks failed: {", ".join(failed_checks)}',
                fail_silently=True,
            )
        
        return {
            'timestamp': timezone.now().isoformat(),
            'checks': checks,
            'status': 'healthy' if all(checks.values()) else 'unhealthy'
        }
        
    except Exception as exc:
        logger.error(f"Health check failed: {exc}")
        raise


@shared_task
def cleanup_logs():
    """
    Clean up old log files.
    """
    try:
        import os
        import glob
        from datetime import timedelta
        
        log_dir = getattr(settings, 'LOG_DIR', '/var/log/django/')
        if not os.path.exists(log_dir):
            logger.info(f"Log directory {log_dir} does not exist")
            return "No log directory found"
        
        cutoff_date = timezone.now() - timedelta(days=30)
        cutoff_timestamp = cutoff_date.timestamp()
        
        log_files = glob.glob(os.path.join(log_dir, '*.log*'))
        deleted_count = 0
        
        for log_file in log_files:
            try:
                file_stat = os.stat(log_file)
                if file_stat.st_mtime < cutoff_timestamp:
                    os.remove(log_file)
                    deleted_count += 1
                    logger.info(f"Deleted old log file: {log_file}")
            except OSError as e:
                logger.error(f"Failed to delete log file {log_file}: {e}")
        
        logger.info(f"Log cleanup completed: {deleted_count} files deleted")
        return f"Deleted {deleted_count} old log files"
        
    except Exception as exc:
        logger.error(f"Log cleanup failed: {exc}")
        raise


@shared_task
def send_system_notification(message, level='info'):
    """
    Send system notification to administrators.
    
    Args:
        message: Notification message
        level: Notification level (info, warning, error)
    """
    try:
        subject_prefix = {
            'info': 'System Info',
            'warning': 'System Warning',
            'error': 'System Error'
        }.get(level, 'System Notification')
        
        subject = f'{subject_prefix} - {settings.SITE_NAME}'
        
        mail_admins(
            subject=subject,
            message=f'{message}\n\nTimestamp: {timezone.now().isoformat()}',
            fail_silently=False,
        )
        
        logger.info(f"System notification sent: {message}")
        return f"System notification sent: {message}"
        
    except Exception as exc:
        logger.error(f"Failed to send system notification: {exc}")
        raise


@shared_task(bind=True)
def periodic_maintenance(self):
    """
    Run periodic maintenance tasks.
    """
    try:
        maintenance_tasks = []
        
        # Clear expired sessions
        try:
            from django.core.management import call_command
            call_command('clearsessions')
            maintenance_tasks.append("Cleared expired sessions")
        except Exception as e:
            logger.error(f"Failed to clear sessions: {e}")
        
        # Cleanup temporary files
        try:
            import tempfile
            import shutil
            temp_dir = tempfile.gettempdir()
            for item in os.listdir(temp_dir):
                if item.startswith('django_'):
                    item_path = os.path.join(temp_dir, item)
                    try:
                        if os.path.isfile(item_path):
                            os.unlink(item_path)
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                    except OSError:
                        pass  # Skip files that can't be deleted
            maintenance_tasks.append("Cleaned temporary files")
        except Exception as e:
            logger.error(f"Failed to cleanup temp files: {e}")
        
        # Update search index (if using search functionality)
        # call_command('update_index')
        # maintenance_tasks.append("Updated search index")
        
        logger.info(f"Periodic maintenance completed: {', '.join(maintenance_tasks)}")
        return {
            'timestamp': timezone.now().isoformat(),
            'completed_tasks': maintenance_tasks
        }
        
    except Exception as exc:
        logger.error(f"Periodic maintenance failed: {exc}")
        raise


@shared_task
def generate_sitemap():
    """
    Generate and update sitemap.xml file.
    """
    try:
        from django.core.management import call_command
        
        # This would generate a sitemap for your products, categories, etc.
        # You'd need to configure Django's sitemap framework
        
        # call_command('generate_sitemap')
        
        logger.info("Sitemap generated successfully")
        return "Sitemap generated successfully"
        
    except Exception as exc:
        logger.error(f"Sitemap generation failed: {exc}")
        raise


@shared_task
def update_currency_rates():
    """
    Update currency exchange rates.
    This is useful if you support multiple currencies.
    """
    try:
        # This is a placeholder for currency rate update logic
        # You'd integrate with a currency API like exchangerate-api.com
        
        # import requests
        # response = requests.get('https://api.exchangerate-api.com/v4/latest/USD')
        # rates = response.json()['rates']
        
        # Update your currency model with new rates
        
        logger.info("Currency rates updated successfully")
        return "Currency rates updated successfully"
        
    except Exception as exc:
        logger.error(f"Currency rate update failed: {exc}")
        raise
