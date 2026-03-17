from django.contrib import admin
from .models import Service, Payment, PaymentRefund

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'service_type', 'price', 'is_active', 'created_at']
    list_filter = ['service_type', 'is_active']
    search_fields = ['name', 'description']
    readonly_fields = ['uuid', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('uuid', 'name', 'description', 'service_type')
        }),
        ('Pricing', {
            'fields': ('price', 'is_custom_amount', 'currency')
        }),
        ('Availability', {
            'fields': ('is_active', 'available_from', 'available_until', 'max_quantity')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'payer_name', 'amount', 'currency', 'status', 'payment_method', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['transaction_id', 'payer_name', 'payer_email']
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'completed_at']
    
    fieldsets = (
        ('Transaction Information', {
            'fields': ('uuid', 'transaction_id', 'status', 'payment_method')
        }),
        ('Payer Information', {
            'fields': ('user', 'payer_name', 'payer_email', 'payer_phone')
        }),
        ('Payment Details', {
            'fields': ('service', 'description', 'amount', 'currency', 'quantity')
        }),
        ('Gateway Data', {
            'fields': ('gateway_response', 'metadata'),
            'classes': ('collapse',)
        }),
        ('Receipt Information', {
            'fields': ('receipt_sent', 'receipt_sent_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(PaymentRefund)
class PaymentRefundAdmin(admin.ModelAdmin):
    list_display = ['refund_id', 'payment', 'amount', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['refund_id', 'payment__transaction_id']
    readonly_fields = ['created_at', 'processed_at']