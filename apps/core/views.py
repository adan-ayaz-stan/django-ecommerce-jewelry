from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
from django.db import models
from django.utils import timezone
from .models import SiteConfiguration, ContactMessage, Newsletter
from .serializers import (
    SiteConfigurationSerializer, ContactMessageSerializer, 
    ContactMessageCreateSerializer, ContactMessageResponseSerializer,
    NewsletterSubscriptionSerializer, NewsletterUnsubscribeSerializer,
    SiteStatsSerializer, SiteHealthSerializer
)
from products.models import Product
from orders.models import Order
from users.models import User


class HomeView(APIView):
    """Home page view."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        # Get featured products, recent collections, etc.
        featured_products = Product.objects.filter(is_active=True, is_featured=True)[:8]
        
        response_data = {
            'message': 'Welcome to Jewelry Store',
            'featured_products_count': featured_products.count(),
            'total_products': Product.objects.filter(is_active=True).count()
        }
        
        return Response(response_data)


class AboutView(APIView):
    """About page view."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({
            'title': 'About Us',
            'content': 'Welcome to our jewelry store...',
            'message': 'About page endpoint'
        })


class ContactView(APIView):
    """Contact page view."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        """Get contact information."""
        try:
            site_config = SiteConfiguration.objects.first()
            return Response({
                'contact_email': site_config.contact_email if site_config else settings.DEFAULT_FROM_EMAIL,
                'contact_phone': site_config.contact_phone if site_config else '',
                'address': site_config.address if site_config else '',
                'business_hours': site_config.business_hours if site_config else {}
            })
        except Exception:
            return Response({
                'contact_email': settings.DEFAULT_FROM_EMAIL,
                'contact_phone': '',
                'address': '',
                'business_hours': {}
            })

    def post(self, request):
        """Submit contact form."""
        serializer = ContactMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        message = serializer.save()
        
        # Send notification email to admin
        try:
            send_mail(
                subject=f'New Contact Message: {message.subject}',
                message=f'From: {message.name} ({message.email})\n\n{message.message}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.DEFAULT_FROM_EMAIL],
                fail_silently=True,
            )
        except Exception:
            pass  # Continue even if email fails
        
        return Response({
            'message': 'Contact message submitted successfully.',
            'contact_message': ContactMessageSerializer(message).data
        }, status=status.HTTP_201_CREATED)


class ContactMessageView(APIView):
    """Contact message management for admin."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        """Get all contact messages."""
        messages = ContactMessage.objects.all().order_by('-created_at')
        serializer = ContactMessageSerializer(messages, many=True)
        return Response(serializer.data)

    def post(self, request):
        """Create contact message (admin only)."""
        serializer = ContactMessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = serializer.save()
        return Response(ContactMessageSerializer(message).data, status=status.HTTP_201_CREATED)

    def put(self, request, pk):
        """Respond to contact message."""
        message = get_object_or_404(ContactMessage, pk=pk)
        serializer = ContactMessageResponseSerializer(
            message, 
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        # Send response email to user
        try:
            send_mail(
                subject=f'Re: {message.subject}',
                message=message.response,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[message.email],
                fail_silently=True,
            )
        except Exception:
            pass
        
        return Response(ContactMessageSerializer(message).data)


class NewsletterSubscribeView(APIView):
    """Newsletter subscription."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Subscribe to newsletter."""
        serializer = NewsletterSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        subscription = serializer.save()
        
        # Send welcome email
        try:
            send_mail(
                subject='Welcome to Our Newsletter',
                message='Thank you for subscribing to our newsletter!',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[subscription.email],
                fail_silently=True,
            )
        except Exception:
            pass
        
        return Response({
            'message': 'Successfully subscribed to newsletter.',
            'subscription': serializer.data
        }, status=status.HTTP_201_CREATED)


class NewsletterUnsubscribeView(APIView):
    """Newsletter unsubscription."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Unsubscribe from newsletter."""
        serializer = NewsletterUnsubscribeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        newsletter = serializer.context['newsletter']
        newsletter.is_active = False
        newsletter.save()
        
        return Response({'message': 'Successfully unsubscribed from newsletter.'})


class SiteConfigurationView(APIView):
    """Site configuration management."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        """Get site configuration."""
        try:
            config = SiteConfiguration.objects.first()
            if not config:
                config = SiteConfiguration.objects.create()
            serializer = SiteConfigurationSerializer(config)
            return Response(serializer.data)
        except Exception:
            return Response({'error': 'Configuration not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request):
        """Update site configuration."""
        try:
            config = SiteConfiguration.objects.first()
            if not config:
                config = SiteConfiguration.objects.create()
            
            serializer = SiteConfigurationSerializer(config, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class SiteStatsView(APIView):
    """Site statistics for admin dashboard."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        """Get site statistics."""
        stats = {
            'total_products': Product.objects.filter(is_active=True).count(),
            'total_orders': Order.objects.count(),
            'total_users': User.objects.filter(is_active=True).count(),
            'total_revenue': Order.objects.filter(
                payment_status='completed'
            ).aggregate(total=models.Sum('total_amount'))['total'] or 0,
            'recent_orders': Order.objects.filter(
                created_at__gte=timezone.now() - timezone.timedelta(days=7)
            ).count(),
            'pending_messages': ContactMessage.objects.filter(is_read=False).count()
        }
        
        serializer = SiteStatsSerializer(stats)
        return Response(serializer.data)


class SiteHealthView(APIView):
    """Site health check."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        """Check site health."""
        health_status = {
            'database': 'ok',
            'cache': 'ok',
            'storage': 'ok',
            'email': 'ok',
            'payment_gateway': 'ok',
            'overall_status': 'healthy'
        }
        
        # Add actual health checks here
        try:
            # Test database
            User.objects.first()
        except Exception:
            health_status['database'] = 'error'
            health_status['overall_status'] = 'unhealthy'
        
        # Add more health checks as needed
        
        serializer = SiteHealthSerializer(health_status)
        return Response(serializer.data)
