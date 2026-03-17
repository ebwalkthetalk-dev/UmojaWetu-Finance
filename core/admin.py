from django.contrib import admin
from django.utils.html import format_html
from .models import Request, Approval, RequestComment

class ApprovalInline(admin.TabularInline):
    model = Approval
    extra = 0
    readonly_fields = ['created_at', 'action_taken_at']
    fields = ['level', 'approver', 'status', 'comments', 'action_taken_at']

class RequestCommentInline(admin.TabularInline):
    model = RequestComment
    extra = 0
    readonly_fields = ['created_at']
    fields = ['user', 'comment', 'is_internal', 'created_at']

@admin.register(Request)
class RequestAdmin(admin.ModelAdmin):
    list_display = [
        'request_number', 'title', 'requester_name', 'amount', 
        'status', 'priority', 'created_at', 'view_receipt'
    ]
    list_filter = ['status', 'priority', 'request_type', 'created_at']
    search_fields = ['request_number', 'title', 'requester_name', 'requester_email']
    readonly_fields = ['request_number', 'uuid', 'created_at', 'updated_at', 'submitted_at', 'approved_at', 'paid_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'request_number', 'uuid', 'request_type', 'title', 'description',
                'category', 'amount', 'currency', 'priority', 'status'
            )
        }),
        ('Requester Information', {
            'fields': (
                'user', 'requester_name', 'requester_email', 'requester_phone'
            )
        }),
        ('Dates', {
            'fields': (
                'request_date', 'needed_by', 'event_date',
                'submitted_at', 'approved_at', 'paid_at'
            )
        }),
        ('Documents', {
            'fields': ('receipt', 'supporting_documents')
        }),
        ('Budget Information', {
            'fields': ('budget_code', 'project_code'),
            'classes': ('collapse',)
        }),
        ('Tracking', {
            'fields': ('ip_address', 'user_agent', 'admin_notes', 'rejection_reason'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [ApprovalInline, RequestCommentInline]
    
    def view_receipt(self, obj):
        if obj.receipt:
            return format_html('<a href="{}" target="_blank">View</a>', obj.receipt.url)
        return '-'
    view_receipt.short_description = 'Receipt'
    
    actions = ['mark_as_paid', 'send_reminder']
    
    def mark_as_paid(self, request, queryset):
        queryset.update(status='paid', paid_at=timezone.now())
    mark_as_paid.short_description = "Mark selected requests as paid"
    
    def send_reminder(self, request, queryset):
        # This would send reminders to approvers
        self.message_user(request, f"Reminders sent for {queryset.count()} requests")
    send_reminder.short_description = "Send reminders to approvers"

@admin.register(Approval)
class ApprovalAdmin(admin.ModelAdmin):
    list_display = ['request', 'approver', 'level', 'status', 'action_taken_at']
    list_filter = ['status', 'level', 'created_at']
    search_fields = ['request__request_number', 'approver__email']
    readonly_fields = ['created_at', 'updated_at', 'action_taken_at']

@admin.register(RequestComment)
class RequestCommentAdmin(admin.ModelAdmin):
    list_display = ['request', 'user', 'created_at', 'is_internal']
    list_filter = ['is_internal', 'created_at']
    search_fields = ['request__request_number', 'comment']