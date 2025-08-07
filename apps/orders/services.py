"""
Stripe payment service for handling payments, webhooks, and refunds.
"""
import stripe
import logging
from decimal import Decimal
from django.conf import settings
from django.contrib.auth import get_user_model
from .models import Order, Payment
from products.models import Product, ProductVariant

# Configure Stripe
stripe.api_key = getattr(settings, 'STRIPE_SECRET_KEY', '')
logger = logging.getLogger(__name__)

User = get_user_model()


class StripeService:
    """Service for handling Stripe operations."""
    
    @staticmethod
    def create_payment_intent(amount, currency='usd', metadata=None):
        """Create a Stripe payment intent."""
        try:
            intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Convert to cents
                currency=currency,
                payment_method_types=['card'],
                metadata=metadata or {},
                automatic_payment_methods={'enabled': True}
            )
            
            logger.info(f"Payment intent created: {intent.id}")
            return intent
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payment intent: {str(e)}")
            raise e

    @staticmethod
    def confirm_payment_intent(payment_intent_id, payment_method_id=None):
        """Confirm a Stripe payment intent."""
        try:
            if payment_method_id:
                intent = stripe.PaymentIntent.confirm(
                    payment_intent_id,
                    payment_method=payment_method_id
                )
            else:
                intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            
            logger.info(f"Payment intent status: {intent.status}")
            return intent
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error confirming payment: {str(e)}")
            raise e

    @staticmethod
    def create_refund(payment_intent_id, amount=None, reason='requested_by_customer'):
        """Create a refund for a payment."""
        try:
            refund_data = {
                'payment_intent': payment_intent_id,
                'reason': reason
            }
            
            if amount:
                refund_data['amount'] = int(amount * 100)  # Convert to cents
            
            refund = stripe.Refund.create(**refund_data)
            
            logger.info(f"Refund created: {refund.id}")
            return refund
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating refund: {str(e)}")
            raise e

    @staticmethod
    def create_customer(user):
        """Create a Stripe customer."""
        try:
            customer = stripe.Customer.create(
                email=user.email,
                name=f"{user.first_name} {user.last_name}".strip(),
                metadata={'user_id': user.id}
            )
            
            # Update user with Stripe customer ID
            user.stripe_customer_id = customer.id
            user.save()
            
            logger.info(f"Stripe customer created: {customer.id}")
            return customer
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating customer: {str(e)}")
            raise e

    @staticmethod
    def get_or_create_customer(user):
        """Get or create a Stripe customer for the user."""
        if hasattr(user, 'stripe_customer_id') and user.stripe_customer_id:
            try:
                customer = stripe.Customer.retrieve(user.stripe_customer_id)
                return customer
            except stripe.error.StripeError:
                # Customer doesn't exist, create new one
                pass
        
        return StripeService.create_customer(user)

    @staticmethod
    def handle_webhook_event(event):
        """Handle Stripe webhook events."""
        event_type = event['type']
        logger.info(f"Handling webhook event: {event_type}")
        
        if event_type == 'payment_intent.succeeded':
            return StripeService._handle_payment_succeeded(event['data']['object'])
        
        elif event_type == 'payment_intent.payment_failed':
            return StripeService._handle_payment_failed(event['data']['object'])
        
        elif event_type == 'charge.dispute.created':
            return StripeService._handle_dispute_created(event['data']['object'])
        
        else:
            logger.info(f"Unhandled webhook event: {event_type}")
            return True

    @staticmethod
    def _handle_payment_succeeded(payment_intent):
        """Handle successful payment."""
        try:
            order = Order.objects.get(
                stripe_payment_intent_id=payment_intent['id']
            )
            
            if order.payment_status != Order.PaymentStatus.PAID:
                order.payment_status = Order.PaymentStatus.PAID
                order.status = Order.OrderStatus.CONFIRMED
                order.save()
                
                # Create payment record
                Payment.objects.create(
                    order=order,
                    amount=Decimal(payment_intent['amount']) / 100,
                    currency=payment_intent['currency'],
                    stripe_payment_intent_id=payment_intent['id'],
                    status='completed'
                )
                
                # TODO: Send order confirmation email
                # TODO: Update inventory
                
                logger.info(f"Payment succeeded for order {order.order_number}")
            
            return True
            
        except Order.DoesNotExist:
            logger.error(f"Order not found for payment intent {payment_intent['id']}")
            return False
        except Exception as e:
            logger.error(f"Error handling payment success: {str(e)}")
            return False

    @staticmethod
    def _handle_payment_failed(payment_intent):
        """Handle failed payment."""
        try:
            order = Order.objects.get(
                stripe_payment_intent_id=payment_intent['id']
            )
            
            order.payment_status = Order.PaymentStatus.FAILED
            order.save()
            
            # TODO: Send payment failure notification
            
            logger.info(f"Payment failed for order {order.order_number}")
            return True
            
        except Order.DoesNotExist:
            logger.error(f"Order not found for payment intent {payment_intent['id']}")
            return False
        except Exception as e:
            logger.error(f"Error handling payment failure: {str(e)}")
            return False

    @staticmethod
    def _handle_dispute_created(charge):
        """Handle charge dispute."""
        try:
            # Find order by charge ID or payment intent
            # TODO: Implement dispute handling logic
            logger.warning(f"Dispute created for charge {charge['id']}")
            return True
            
        except Exception as e:
            logger.error(f"Error handling dispute: {str(e)}")
            return False
