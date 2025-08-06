from rest_framework import serializers
from .models import SiteConfiguration, ContactMessage, Newsletter, EmailTemplate


class SiteConfigurationSerializer(serializers.ModelSerializer):
    """Site configuration serializer."""
    
    class Meta:
        model = SiteConfiguration
        fields = [
            'site_name', 'site_description', 'site_logo', 'favicon',
            'contact_email', 'contact_phone', 'address', 'social_media_links',
            'business_hours', 'currency', 'timezone', 'language',
            'maintenance_mode', 'maintenance_message', 'google_analytics_id',
            'facebook_pixel_id', 'seo_meta_title', 'seo_meta_description',
            'seo_keywords'
        ]


class ContactMessageSerializer(serializers.ModelSerializer):
    """Contact message serializer."""
    
    class Meta:
        model = ContactMessage
        fields = [
            'id', 'name', 'email', 'phone', 'subject', 'message',
            'is_read', 'response', 'responded_by', 'created_at'
        ]
        read_only_fields = ['id', 'is_read', 'response', 'responded_by', 'created_at']


class ContactMessageCreateSerializer(serializers.ModelSerializer):
    """Contact message creation serializer."""
    
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'phone', 'subject', 'message']

    def validate_email(self, value):
        if not value:
            raise serializers.ValidationError("Email is required.")
        return value.lower()

    def validate_message(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Message must be at least 10 characters long.")
        return value.strip()


class ContactMessageResponseSerializer(serializers.ModelSerializer):
    """Contact message response serializer for admin."""
    
    class Meta:
        model = ContactMessage
        fields = ['response']

    def update(self, instance, validated_data):
        instance.response = validated_data['response']
        instance.responded_by = self.context['request'].user
        instance.is_read = True
        instance.save()
        return instance


class NewsletterSubscriptionSerializer(serializers.ModelSerializer):
    """Newsletter subscription serializer."""
    
    class Meta:
        model = Newsletter
        fields = ['email', 'first_name', 'last_name', 'is_active']
        read_only_fields = ['is_active']

    def validate_email(self, value):
        if Newsletter.objects.filter(email=value.lower()).exists():
            raise serializers.ValidationError("This email is already subscribed.")
        return value.lower()

    def create(self, validated_data):
        validated_data['is_active'] = True
        return super().create(validated_data)


class NewsletterUnsubscribeSerializer(serializers.Serializer):
    """Newsletter unsubscribe serializer."""
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            newsletter = Newsletter.objects.get(email=value.lower(), is_active=True)
            self.context['newsletter'] = newsletter
            return value.lower()
        except Newsletter.DoesNotExist:
            raise serializers.ValidationError("Email not found in newsletter list.")


class EmailTemplateSerializer(serializers.ModelSerializer):
    """Email template serializer."""
    
    class Meta:
        model = EmailTemplate
        fields = [
            'id', 'name', 'subject', 'html_content', 'text_content',
            'is_active', 'created_at', 'updated_at'
        ]


class SiteStatsSerializer(serializers.Serializer):
    """Site statistics serializer."""
    total_products = serializers.IntegerField(read_only=True)
    total_orders = serializers.IntegerField(read_only=True)
    total_users = serializers.IntegerField(read_only=True)
    total_revenue = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    recent_orders = serializers.IntegerField(read_only=True)
    pending_messages = serializers.IntegerField(read_only=True)


class SiteHealthSerializer(serializers.Serializer):
    """Site health check serializer."""
    database = serializers.CharField(read_only=True)
    cache = serializers.CharField(read_only=True)
    storage = serializers.CharField(read_only=True)
    email = serializers.CharField(read_only=True)
    payment_gateway = serializers.CharField(read_only=True)
    overall_status = serializers.CharField(read_only=True)
