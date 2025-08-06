from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('site-config/', views.SiteConfigurationView.as_view(), name='site-config'),
    path('contact/', views.ContactMessageView.as_view(), name='contact'),
    path('newsletter/subscribe/', views.NewsletterSubscribeView.as_view(), name='newsletter-subscribe'),
    path('newsletter/unsubscribe/', views.NewsletterUnsubscribeView.as_view(), name='newsletter-unsubscribe'),
]
