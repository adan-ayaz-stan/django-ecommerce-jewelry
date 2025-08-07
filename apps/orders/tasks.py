"""
Celery tasks for the orders app.
"""
import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from .models import Order, OrderItem, Payment
from products.models import Product

logger = logging.getLogger(__name__)


@shared_task(bind=True, retry_backoff=60, max_retries=3)
def send_order_confirmation_email(self, order_id):
    """
    Send order confirmation email to customer.
    
    Args:
        order_id: ID of the order to send confirmation for
    """
    try:
        order = Order.objects.select_related('user').prefetch_related(
            'items__product'
        ).get(id=order_id)
        
        subject = f'Order Confirmation - #{order.order_number}'
        
        # Calculate order totals
        items_total = sum(item.price * item.quantity for item in order.items.all())
        
        context = {
            'order': order,
            'items_total': items_total,
            'site_name': settings.SITE_NAME,
            'site_url': settings.SITE_URL,
        }
        
        # Render HTML email
        html_message = render_to_string('orders/order_confirmation_email.html', context)
        
        # Create plain text version
        plain_message = render_to_string('orders/order_confirmation_email.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Order confirmation email sent for order {order.order_number}")
        return f"Order confirmation sent for {order.order_number}"
        
    except Order.DoesNotExist:
        logger.error(f"Order with ID {order_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to send order confirmation for order {order_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=60, max_retries=3)
def send_order_status_update_email(self, order_id, old_status, new_status):
    """
    Send order status update email to customer.
    
    Args:
        order_id: ID of the order
        old_status: Previous order status
        new_status: New order status
    """
    try:
        order = Order.objects.select_related('user').get(id=order_id)
        
        subject = f'Order Update - #{order.order_number}'
        
        context = {
            'order': order,
            'old_status': old_status,
            'new_status': new_status,
            'site_name': settings.SITE_NAME,
            'site_url': settings.SITE_URL,
        }
        
        # Render HTML email
        html_message = render_to_string('orders/order_status_update_email.html', context)
        
        # Create plain text version
        plain_message = render_to_string('orders/order_status_update_email.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Status update email sent for order {order.order_number}")
        return f"Status update sent for {order.order_number}"
        
    except Order.DoesNotExist:
        logger.error(f"Order with ID {order_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to send status update for order {order_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=300, max_retries=3)
def update_inventory_after_order(self, order_id):
    """
    Update product inventory after order is placed.
    
    Args:
        order_id: ID of the order to process inventory for
    """
    try:
        order = Order.objects.prefetch_related('items__product').get(id=order_id)
        
        updated_products = []
        for item in order.items.all():
            product = item.product
            if product.stock >= item.quantity:
                # Update stock
                product.stock -= item.quantity
                product.save(update_fields=['stock'])
                updated_products.append({
                    'product_id': product.id,
                    'name': product.name,
                    'quantity_sold': item.quantity,
                    'remaining_stock': product.stock
                })
                
                logger.info(
                    f"Updated inventory for product {product.name}: "
                    f"sold {item.quantity}, remaining {product.stock}"
                )
            else:
                logger.warning(
                    f"Insufficient stock for product {product.name}: "
                    f"requested {item.quantity}, available {product.stock}"
                )
        
        return {
            'order_id': order_id,
            'updated_products': updated_products
        }
        
    except Order.DoesNotExist:
        logger.error(f"Order with ID {order_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to update inventory for order {order_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, retry_backoff=300, max_retries=3)
def process_payment_confirmation(self, payment_id):
    """
    Process payment confirmation and update order status.
    
    Args:
        payment_id: ID of the payment to process
    """
    try:
        payment = Payment.objects.select_related('order').get(id=payment_id)
        order = payment.order
        
        if payment.status == 'completed':
            # Update order status
            old_status = order.status
            order.status = 'processing'
            order.payment_status = 'paid'
            order.paid_at = timezone.now()
            order.save(update_fields=['status', 'payment_status', 'paid_at'])
            
            # Send status update email
            send_order_status_update_email.delay(order.id, old_status, 'processing')
            
            # Update inventory
            update_inventory_after_order.delay(order.id)
            
            logger.info(f"Payment confirmed for order {order.order_number}")
            return f"Payment processed for order {order.order_number}"
        else:
            logger.warning(f"Payment {payment_id} status is not completed: {payment.status}")
            return f"Payment {payment_id} not completed"
            
    except Payment.DoesNotExist:
        logger.error(f"Payment with ID {payment_id} not found")
        raise
    except Exception as exc:
        logger.error(f"Failed to process payment {payment_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task
def cleanup_abandoned_carts():
    """
    Clean up abandoned shopping carts.
    This task should be run periodically (e.g., daily).
    """
    try:
        from django.utils import timezone
        from datetime import timedelta
        from cart.models import Cart
        
        # Delete carts older than 7 days with no activity
        cutoff_time = timezone.now() - timedelta(days=7)
        
        abandoned_carts = Cart.objects.filter(
            updated_at__lt=cutoff_time,
            user__isnull=True  # Anonymous carts
        )
        
        count = abandoned_carts.count()
        abandoned_carts.delete()
        
        logger.info(f"Cleaned up {count} abandoned carts")
        return f"Cleaned up {count} abandoned carts"
        
    except Exception as exc:
        logger.error(f"Failed to cleanup abandoned carts: {exc}")
        raise


@shared_task
def generate_sales_report():
    """
    Generate daily sales report.
    This task should be run daily.
    """
    try:
        from django.utils import timezone
        from datetime import timedelta
        
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)
        
        # Get orders from yesterday
        orders = Order.objects.filter(
            created_at__date=yesterday,
            status__in=['processing', 'shipped', 'delivered']
        )
        
        total_orders = orders.count()
        total_revenue = sum(order.total for order in orders)
        
        # Get top selling products
        from django.db.models import Sum
        top_products = OrderItem.objects.filter(
            order__created_at__date=yesterday
        ).values(
            'product__name'
        ).annotate(
            total_sold=Sum('quantity')
        ).order_by('-total_sold')[:5]
        
        report = {
            'date': str(yesterday),
            'total_orders': total_orders,
            'total_revenue': float(total_revenue),
            'top_products': list(top_products)
        }
        
        # Here you could send the report via email or save to database
        logger.info(f"Generated sales report for {yesterday}: {total_orders} orders, ${total_revenue}")
        
        return report
        
    except Exception as exc:
        logger.error(f"Failed to generate sales report: {exc}")
        raise


@shared_task(bind=True)
def check_low_inventory(self):
    """
    Check for products with low inventory and send alerts.
    """
    try:
        low_stock_threshold = getattr(settings, 'LOW_STOCK_THRESHOLD', 10)
        
        low_stock_products = Product.objects.filter(
            stock__lte=low_stock_threshold,
            is_active=True
        )
        
        if low_stock_products.exists():
            products_data = []
            for product in low_stock_products:
                products_data.append({
                    'name': product.name,
                    'sku': product.sku,
                    'current_stock': product.stock,
                    'threshold': low_stock_threshold
                })
            
            # Send email alert to admin
            subject = f'Low Inventory Alert - {settings.SITE_NAME}'
            message = f"The following products are running low on inventory:\n\n"
            
            for product_data in products_data:
                message += f"- {product_data['name']} (SKU: {product_data['sku']}): "
                message += f"{product_data['current_stock']} units remaining\n"
            
            admin_emails = [admin[1] for admin in settings.ADMINS]
            if admin_emails:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=admin_emails,
                    fail_silently=False,
                )
            
            logger.info(f"Low inventory alert sent for {len(products_data)} products")
            return f"Low inventory alert sent for {len(products_data)} products"
        else:
            logger.info("No products with low inventory found")
            return "No products with low inventory"
            
    except Exception as exc:
        logger.error(f"Failed to check low inventory: {exc}")
        raise
