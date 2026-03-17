from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Public request submission (accessible without login)
    path('submit-request/', views.submit_request, name='submit_request'),
    
    # User dashboard (requires login)
    path('my-requests/', views.my_requests, name='my_requests'),
    path('request/<str:request_number>/', views.request_detail, name='request_detail'),
    
    # Receipt view
    path('receipt/<str:request_number>/', views.view_receipt, name='view_receipt'),
    
    # Approver views (requires approver permissions)
    path('approver-dashboard/', views.approver_dashboard, name='approver_dashboard'),
    path('process-approval/<int:approval_id>/', views.process_approval, name='process_approval'),
    
    # Test email view (superuser only)
    path('test-email/', views.test_email, name='test_email'),
]