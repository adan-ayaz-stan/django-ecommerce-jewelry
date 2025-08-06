from django.db import models


class TimeStampedModel(models.Model):
    """
    Abstract base model that provides self-updating
    created_at and updated_at fields.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SiteConfiguration(models.Model):
    """
    Site-wide configuration settings.
    """
    site_name = models.CharField(max_length=100, default="Jewelry Store")
    site_description = models.TextField(blank=True)
    site_logo = models.ImageField(upload_to='site/', blank=True, null=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    
    # Social media links
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    
    # Business hours
    business_hours = models.TextField(blank=True, help_text="Store business hours")
    
    # SEO settings
    meta_keywords = models.TextField(blank=True)
    meta_description = models.TextField(blank=True)
    
    # Features toggles
    enable_reviews = models.BooleanField(default=True)
    enable_wishlist = models.BooleanField(default=True)
    enable_guest_checkout = models.BooleanField(default=True)
    require_account_verification = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site Configuration"
        verbose_name_plural = "Site Configuration"

    def __str__(self):
        return self.site_name

    def save(self, *args, **kwargs):
        # Ensure only one configuration exists
        if not self.pk and SiteConfiguration.objects.exists():
            raise ValueError("Only one SiteConfiguration instance is allowed.")
        super().save(*args, **kwargs)

    @classmethod
    def get_config(cls):
        """Get or create site configuration."""
        config, created = cls.objects.get_or_create(
            pk=1,
            defaults={
                'site_name': 'Jewelry Store',
                'contact_email': 'contact@jewelrystore.com',
            }
        )
        return config


class EmailTemplate(models.Model):
    """
    Email templates for various system emails.
    """
    
    TEMPLATE_TYPES = [
        ('welcome', 'Welcome Email'),
        ('order_confirmation', 'Order Confirmation'),
        ('order_shipped', 'Order Shipped'),
        ('order_delivered', 'Order Delivered'),
        ('password_reset', 'Password Reset'),
        ('email_verification', 'Email Verification'),
        ('newsletter', 'Newsletter'),
    ]
    
    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES, unique=True)
    subject = models.CharField(max_length=200)
    html_content = models.TextField(help_text="HTML email content")
    text_content = models.TextField(help_text="Plain text email content", blank=True)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['template_type']

    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"


class Newsletter(models.Model):
    """
    Newsletter subscriptions.
    """
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.email

    def unsubscribe(self):
        """Unsubscribe from newsletter."""
        from django.utils import timezone
        self.is_active = False
        self.unsubscribed_at = timezone.now()
        self.save()


class ContactMessage(models.Model):
    """
    Contact form messages.
    """
    
    SUBJECT_CHOICES = [
        ('general', 'General Inquiry'),
        ('order', 'Order Question'),
        ('return', 'Return/Exchange'),
        ('product', 'Product Question'),
        ('technical', 'Technical Support'),
        ('wholesale', 'Wholesale Inquiry'),
    ]
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    message = models.TextField()
    
    is_read = models.BooleanField(default=False)
    is_responded = models.BooleanField(default=False)
    response = models.TextField(blank=True)
    responded_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contact_responses'
    )
    responded_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Message from {self.name} - {self.get_subject_display()}"

    def mark_as_read(self):
        """Mark message as read."""
        self.is_read = True
        self.save()

    def add_response(self, response_text, responded_by):
        """Add response to the message."""
        from django.utils import timezone
        self.response = response_text
        self.responded_by = responded_by
        self.responded_at = timezone.now()
        self.is_responded = True
        self.is_read = True
        self.save()
