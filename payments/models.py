from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()

# Payment Reference Types
REFERENCE_TYPES = (
    ('sponsor', 'Sponsor (AGS26)'),
    ('wawakilishi', 'Organiser (AGW26)'),  # Changed from Wawakilishi to Organiser
    ('member', 'Member (AGM26)'),
    ('volunteer', 'Volunteer & Others (AGO26)'),
    ('general', 'Non Member'),  # Add this line
)
class Member(models.Model):
    """
    Store member information for QR code generation and payments
    """
    MEMBER_STATUS = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
    )
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    registration_number = models.CharField(max_length=50, unique=True, help_text="Member registration number (e.g., AGM26-001)")
    full_name = models.CharField(max_length=200, help_text="Member's full name")
    email = models.EmailField(blank=True, help_text="Member's email address")
    phone = models.CharField(max_length=20, blank=True, help_text="Member's phone number")
    
    # Member details
    status = models.CharField(max_length=20, choices=MEMBER_STATUS, default='active')
    joined_date = models.DateField(null=True, blank=True)
    
    # QR Code
    qr_code = models.ImageField(upload_to='member_qr_codes/', blank=True, null=True)
    qr_generated = models.BooleanField(default=False)
    qr_generated_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['registration_number']
        indexes = [
            models.Index(fields=['registration_number']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.full_name} ({self.registration_number})"
    
    def generate_qr_filename(self):
        """Generate filename for QR code"""
        return f"member_{self.registration_number}_{self.uuid}.png"


class Service(models.Model):
    """
    Represents a payable service (donation, membership, event ticket, etc.)
    """
    SERVICE_TYPES = (
        ('donation', 'Donation'),
        ('membership', 'Membership Fee'),
        ('event_ticket', 'Event Ticket'),
        ('service_fee', 'Service Fee'),
        ('other', 'Other'),
    )
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES, default='donation')
    
    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, 
                                help_text="Fixed price. Leave blank for custom amount donations")
    is_custom_amount = models.BooleanField(default=False, 
                                          help_text="Allow user to enter custom amount")
    currency = models.CharField(max_length=3, default='GBP')
    
    # Availability
    is_active = models.BooleanField(default=True)
    available_from = models.DateTimeField(default=timezone.now)
    available_until = models.DateTimeField(null=True, blank=True)
    max_quantity = models.IntegerField(default=1, help_text="Maximum quantity per transaction")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['service_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_service_type_display()})"
    
    def is_available(self):
        now = timezone.now()
        if not self.is_active:
            return False
        if self.available_until and now > self.available_until:
            return False
        if now < self.available_from:
            return False
        return True


class Payment(models.Model):
    """
    Tracks all payments made through the system
    """
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('cancelled', 'Cancelled'),
    )
    
    PAYMENT_METHODS = (
        ('stripe', 'Stripe'),
        ('paypal', 'PayPal'),
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer'),
        ('other', 'Other'),
    )
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    transaction_id = models.CharField(max_length=100, unique=True, help_text="Payment gateway transaction ID")
    
    # Who paid
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    payer_name = models.CharField(max_length=255)
    payer_email = models.EmailField()
    payer_phone = models.CharField(max_length=20, blank=True)
    
    # Link to Member (if payment is from a registered member)
    member = models.ForeignKey(Member, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    
    # What they paid for
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=500)
    
    # Payment Reference Fields
    reference_type = models.CharField(
        max_length=20, 
        choices=REFERENCE_TYPES,
        default='volunteer',
        help_text="Select your payment reference type"
    )
    
    # Member information (only populated when reference_type = 'member')
    member_name = models.CharField(max_length=200, blank=True, help_text="Member full name")
    member_registration = models.CharField(max_length=50, blank=True, help_text="Member registration number")
    
    # Payment details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='GBP')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    
    # Gateway specific
    gateway_response = models.JSONField(default=dict, blank=True, help_text="Raw response from payment gateway")
    
    # For event tickets or specific items
    quantity = models.IntegerField(default=1)
    metadata = models.JSONField(default=dict, blank=True)
    
    # QR Code fields
    qr_code = models.ImageField(upload_to='qr_codes/', blank=True, null=True)
    qr_generated = models.BooleanField(default=False)
    qr_accessed = models.DateTimeField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Receipt
    receipt_sent = models.BooleanField(default=False)
    receipt_sent_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['transaction_id']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['reference_type']),
            models.Index(fields=['member_registration']),
            models.Index(fields=['member']),  # New index for member lookups
        ]
    
    def __str__(self):
        ref_display = f" [{self.get_reference_type_display()}]" if self.reference_type else ""
        member_info = f" - {self.member_registration}" if self.member_registration else ""
        return f"{self.transaction_id} - £{self.amount}{ref_display}{member_info} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if self.status == 'completed' and not self.completed_at:
            self.completed_at = timezone.now()
        
        # Auto-link to Member if registration number matches
        if self.member_registration and not self.member:
            try:
                member = Member.objects.get(registration_number=self.member_registration)
                self.member = member
            except Member.DoesNotExist:
                pass
                
        super().save(*args, **kwargs)


class PaymentRefund(models.Model):
    """
    Tracks refunds for completed payments
    """
    REFUND_STATUS = (
        ('pending', 'Pending'),
        ('processed', 'Processed'),
        ('failed', 'Failed'),
    )
    
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    refund_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=REFUND_STATUS, default='pending')
    gateway_response = models.JSONField(default=dict, blank=True)
    
    # Who processed the refund
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='processed_refunds')
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Refund {self.refund_id} for {self.payment.transaction_id}"