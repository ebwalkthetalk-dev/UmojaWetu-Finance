from django.urls import path
from . import views

app_name = 'community_events'

urlpatterns = [
    # Static pages first (these should come BEFORE the slug pattern)
    path('my-tickets/', views.my_tickets, name='my_tickets'),
    
    # Event listing
    path('', views.event_list, name='event_list'),
    path('category/<slug:category_slug>/', views.event_list, name='event_list_by_category'),
    
    # Check-in URLs
    path('<int:event_id>/checkin/', views.event_checkin, name='event_checkin'),
    path('<int:event_id>/scan/', views.scan_qr_code, name='scan_qr_code'),
    path('<int:event_id>/stats/', views.checkin_stats, name='checkin_stats'),
    
    # Registration
    path('<slug:slug>/register/', views.event_register, name='event_register'),
    path('<slug:slug>/payment/', views.event_payment, name='event_payment'),
    
    # Confirmation
    path('confirmation/<uuid:registration_uuid>/', views.payment_confirmation, name='payment_confirmation'),
    
    # Event details (this should be LAST because it catches any slug)
    path('<slug:slug>/', views.event_detail, name='event_detail'),
]