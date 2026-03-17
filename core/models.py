from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import MinValueValidator
import uuid

User = get_user_model()

class Request(models.Model):
    """
    Expense/Refund Request Model
    """
    # Request Types
    REQUEST_TYPES = (
        ('expense', 'Expense'),
        ('refund', 'Refund'),
        ('advance', 'Advance Payment'),
    )
    
    # Status Choices
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('level1_approved', 'Level 1 Approved'),
        ('level2_approved', 'Level 2 Approved'),
        ('level3_approved', 'Level 3 Approved'),
        ('level4_approved', 'Level 4 Approved'),
        ('level5_approved', 'Level 5 Approved'),
        ('approved', 'Fully Approved'),
        ('rejected', 'Rejected'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    )
    
    # Priority Levels
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    # Category Choices (20 options as requested)
    CATEGORY_CHOICES = (
        ('funeral_initial', 'Funeral Benefit Payment – Initial'),
        ('funeral_final', 'Funeral Benefit Payment – Final / Balance'),
        ('bereavement_support', 'Bereavement Support Package'),
        ('funeral_transport', 'Funeral Transport Support'),
        ('emergency_assistance', 'Emergency Member Assistance'),
        ('member_refund', 'Member Refund'),
        ('other_refund', 'Other Refund'),
        ('supplier_refund', 'Supplier Refund'),
        ('staff_salaries', 'Staff Salaries & Allowances'),
        ('volunteer_expenses', 'Volunteer Expenses'),
        ('legal_fees', 'Professional & Legal Fees'),
        ('office_rent', 'Office Rent & Utilities'),
        ('office_supplies', 'Office Supplies & Admin Costs'),
        ('insurance', 'Insurance (All Types)'),
        ('it_hardware', 'IT Equipment & Hardware'),
        ('software_subscriptions', 'Software & Online Subscriptions'),
        ('website_hosting', 'Website & Hosting'),
        ('travel_operational', 'Transport & Travel (Operational)'),
        ('marketing', 'Marketing & Community Outreach'),
        ('bank_charges', 'Bank Charges, Audit & Compliance'),
    )
    
    # Basic Information
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    request_number = models.CharField(max_length=20, unique=True, editable=False)
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPES, default='expense')
    
    # Who is making the request
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='requests')
    requester_name = models.CharField(max_length=255, help_text="Name of person requesting (for non-members)")
    requester_email = models.EmailField(help_text="Email of person requesting (for non-members)")
    requester_phone = models.CharField(max_length=20, blank=True, help_text="Phone number of requester")
    
    # Request Details
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(
        max_length=50, 
        choices=CATEGORY_CHOICES,
        default='member_refund',
        help_text="Select the expense category"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    currency = models.CharField(max_length=3, default='GBP')
    
    # Dates
    request_date = models.DateTimeField(default=timezone.now)
    needed_by = models.DateField(null=True, blank=True)
    event_date = models.DateField(null=True, blank=True, help_text="If related to an event")
    
    # Priority and Status
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Receipts and Documents
    receipt = models.FileField(upload_to='receipts/%Y/%m/', blank=True, null=True)
    supporting_documents = models.FileField(upload_to='supporting_docs/%Y/%m/', blank=True, null=True)
    
    # Budget Information
    budget_code = models.CharField(max_length=50, blank=True, help_text="If applicable")
    project_code = models.CharField(max_length=50, blank=True)
    
    # Approval tracking - NEW FIELDS
    total_approvals_required = models.IntegerField(default=6, help_text="Total number of approval steps required")
    minimum_approvals_required = models.IntegerField(default=3, help_text="Minimum approvals needed to proceed")
    approvals_received = models.IntegerField(default=0, help_text="Number of approvals received so far")
    rejections_received = models.IntegerField(default=0, help_text="Number of rejections received so far")
    approval_threshold_met = models.BooleanField(default=False, help_text="Whether minimum approval threshold has been met")
    
    # Tracking
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Notes
    admin_notes = models.TextField(blank=True, help_text="Internal notes for administrators")
    rejection_reason = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['request_number']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['approval_threshold_met']),
        ]
    
    def __str__(self):
        threshold_status = "✓" if self.approval_threshold_met else "✗"
        return f"{self.request_number} - {self.title} ({self.get_status_display()}) [{self.approvals_received}/{self.minimum_approvals_required}{threshold_status}]"
    
    def save(self, *args, **kwargs):
        if not self.request_number:
            # Generate request number: RQ-YYYYMMDD-XXXX
            year = timezone.now().strftime('%Y%m%d')
            last_request = Request.objects.filter(request_number__startswith=f'RQ-{year}').order_by('-request_number').first()
            if last_request:
                last_num = int(last_request.request_number.split('-')[-1])
                new_num = str(last_num + 1).zfill(4)
            else:
                new_num = '0001'
            self.request_number = f'RQ-{year}-{new_num}'
        
        # Set submitted_at when status changes to submitted
        if self.status == 'submitted' and not self.submitted_at:
            self.submitted_at = timezone.now()
        
        # Set approved_at when status changes to approved
        if self.status == 'approved' and not self.approved_at:
            self.approved_at = timezone.now()
        
        super().save(*args, **kwargs)


class Approval(models.Model):
    """
    Multi-level Approval Tracking Model - Supports up to 6 levels
    """
    APPROVAL_STATUS = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('escalated', 'Escalated'),
    )
    
    # Updated to 6 approval levels with descriptive names
    APPROVAL_LEVELS = [
        (1, 'Level 1 - Initial Reviewer'),
        (2, 'Level 2 - Secondary Reviewer'),
        (3, 'Level 3 - Team Lead'),
        (4, 'Level 4 - Department Manager'),
        (5, 'Level 5 - Finance Officer'),
        (6, 'Level 6 - Super Approver'),
    ]
    
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name='approvals')
    approver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='approvals')
    level = models.IntegerField(choices=APPROVAL_LEVELS, default=1)
    status = models.CharField(max_length=20, choices=APPROVAL_STATUS, default='pending')
    
    # Approval Details
    comments = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    action_taken_at = models.DateTimeField(null=True, blank=True)
    
    # Notifications
    notified_at = models.DateTimeField(null=True, blank=True)
    reminded_at = models.DateTimeField(null=True, blank=True)
    reminder_count = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['level', '-created_at']
        unique_together = ['request', 'level']  # One approval per level per request
        indexes = [
            models.Index(fields=['request', 'status']),
            models.Index(fields=['approver', 'status']),
        ]
    
    def __str__(self):
        level_name = dict(self.APPROVAL_LEVELS).get(self.level, f'Level {self.level}')
        return f"{level_name} - {self.request.request_number} - {self.get_status_display()}"
    
    def save(self, *args, **kwargs):
        if self.status in ['approved', 'rejected'] and not self.action_taken_at:
            self.action_taken_at = timezone.now()
        
        # Save the approval first
        super().save(*args, **kwargs)
        
        # Update the parent request's approval counts
        request = self.request
        
        # Store original status to check if we need to save
        original_status = request.status
        original_approvals = request.approvals_received
        original_rejections = request.rejections_received
        original_threshold = request.approval_threshold_met
        
        # Count approvals and rejections
        approvals_count = request.approvals.filter(status='approved').count()
        rejections_count = request.approvals.filter(status='rejected').count()
        
        # Update the request fields
        request.approvals_received = approvals_count
        request.rejections_received = rejections_count
        
        # Check if minimum threshold is met
        if approvals_count >= request.minimum_approvals_required:
            request.approval_threshold_met = True
            # If threshold met and no rejections, mark as approved
            if rejections_count == 0 and request.status not in ['rejected', 'paid', 'approved']:
                request.status = 'approved'
                request.approved_at = timezone.now()
        else:
            request.approval_threshold_met = False
        
        # Update status based on approval level (for intermediate statuses)
        if approvals_count > 0 and rejections_count == 0 and request.status != 'approved':
            # Set status based on highest approved level
            highest_approved = request.approvals.filter(status='approved').order_by('-level').first()
            if highest_approved:
                level = highest_approved.level
                if level == 1 and request.status == 'submitted':
                    request.status = 'level1_approved'
                elif level == 2 and request.status in ['submitted', 'level1_approved']:
                    request.status = 'level2_approved'
                elif level == 3 and request.status in ['submitted', 'level1_approved', 'level2_approved']:
                    request.status = 'level3_approved'
                elif level == 4 and request.status in ['submitted', 'level1_approved', 'level2_approved', 'level3_approved']:
                    request.status = 'level4_approved'
                elif level == 5 and request.status in ['submitted', 'level1_approved', 'level2_approved', 'level3_approved', 'level4_approved']:
                    request.status = 'level5_approved'
        
        # If any rejection, mark as rejected
        if rejections_count > 0 and request.status != 'paid':
            request.status = 'rejected'
        
        # Only save the request if something changed
        if (request.status != original_status or 
            request.approvals_received != original_approvals or 
            request.rejections_received != original_rejections or 
            request.approval_threshold_met != original_threshold):
            
            # Prepare list of fields that might have changed
            update_fields = ['status', 'approvals_received', 'rejections_received', 'approval_threshold_met']
            if request.approved_at:
                update_fields.append('approved_at')
            
            # Save with specific fields to avoid recursion
            request.save(update_fields=update_fields)


class RequestComment(models.Model):
    """
    Comments on Requests (for discussions between approvers and requesters)
    """
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    comment = models.TextField()
    is_internal = models.BooleanField(default=False, help_text="Internal comments visible only to staff")
    
    # Attachments
    attachment = models.FileField(upload_to='comment_attachments/%Y/%m/', blank=True, null=True)
    
    # Tracking
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Comment by {self.user} on {self.request.request_number}"