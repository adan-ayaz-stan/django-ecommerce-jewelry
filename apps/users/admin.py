from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import User, Profile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User admin."""
    
    list_display = (
        'email', 'username', 'first_name', 'last_name', 
        'is_verified', 'is_staff', 'is_active', 'date_joined'
    )
    list_filter = (
        'is_staff', 'is_superuser', 'is_active', 'is_verified', 
        'date_joined', 'last_login'
    )
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    readonly_fields = ('date_joined', 'last_login', 'created_at', 'updated_at')
    
    fieldsets = (
        (None, {'fields': ('email', 'username', 'password')}),
        ('Personal info', {
            'fields': (
                'first_name', 'last_name', 'phone_number', 
                'date_of_birth', 'is_verified'
            )
        }),
        ('Permissions', {
            'fields': (
                'is_active', 'is_staff', 'is_superuser',
                'groups', 'user_permissions'
            ),
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined', 'created_at', 'updated_at')
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email', 'username', 'first_name', 'last_name',
                'password1', 'password2'
            ),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('profile')


class ProfileInline(admin.StackedInline):
    """Profile inline for User admin."""
    model = Profile
    extra = 0
    readonly_fields = ('created_at', 'updated_at')
    fields = (
        'avatar', 'bio', 'shipping_address', 'billing_address',
        'newsletter_subscription', 'created_at', 'updated_at'
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Profile admin."""
    
    list_display = (
        'user_email', 'user_full_name', 'newsletter_subscription',
        'has_avatar', 'created_at'
    )
    list_filter = ('newsletter_subscription', 'created_at')
    search_fields = ('user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Profile Details', {
            'fields': ('avatar', 'bio', 'newsletter_subscription')
        }),
        ('Addresses', {
            'fields': ('shipping_address', 'billing_address')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Email'
    user_email.admin_order_field = 'user__email'

    def user_full_name(self, obj):
        return obj.user.full_name
    user_full_name.short_description = 'Full Name'

    def has_avatar(self, obj):
        return bool(obj.avatar)
    has_avatar.boolean = True
    has_avatar.short_description = 'Avatar'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


# Add Profile inline to User admin
UserAdmin.inlines = [ProfileInline]
