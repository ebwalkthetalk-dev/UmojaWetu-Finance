from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # Service listing
    path('', views.service_list, name='service_list'),
    path('service/<int:service_id>/', views.service_detail, name='service_detail'),
    
    # Donations
    path('donate/', views.donation_page, name='donation'),
    
    # Payment processing
    path('process/', views.process_payment, name='process_payment'),
    path('stripe-payment/', views.stripe_payment, name='stripe_payment'),
    
    # Webhook (for Stripe)
    path('webhook/stripe/', views.stripe_webhook, name='stripe_webhook'),
    
    # Payment outcomes
    path('success/', views.payment_success, name='payment_success'),
    path('cancel/', views.payment_cancel, name='payment_cancel'),
    
    # User payment history
    path('history/', views.payment_history, name='payment_history'),
    
    # Reporting URLs (these were outside the list - now fixed!)
    path('reports/', views.payment_reports, name='payment_reports'),
    path('export/csv/', views.export_payments_csv, name='export_csv'),
]