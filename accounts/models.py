from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _
from phonenumber_field.modelfields import PhoneNumberField
from django.core.validators import MinLengthValidator
import uuid

class User(AbstractUser):
    """
    Custom User Model for UmojaWetu Finance System
    """
    
    # UUID for public identifiers
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    # Contact Information
    phone_number = PhoneNumberField(
        verbose_name=_("Phone Number"),
        help_text=_("Enter phone number with country code (e.g., +254712345678)"),
        blank=True,
        null=True,
        region="KE"
    )
    alternative_phone = PhoneNumberField(
        verbose_name=_("Alternative Phone"),
        blank=True,
        null=True,
        region="KE"
    )
    
    # Member Information
    MEMBERSHIP_TYPES = (
        ('regular', 'Regular Member'),
        ('senior', 'Senior Member (Wazee)'),
        ('honorary', 'Honorary Member'),
        ('non_member', 'Non-Member'),
        ('staff', 'Staff'),
    )
    
    membership_type = models.CharField(
        verbose_name=_("Membership Type"),
        max_length=20,
        choices=MEMBERSHIP_TYPES,
        default='non_member'
    )
    
    is_member = models.BooleanField(
        verbose_name=_("Is Member"),
        default=False
    )
    
    member_since = models.DateField(
        verbose_name=_("Member Since"),
        blank=True,
        null=True
    )
    
    membership_number = models.CharField(
        verbose_name=_("Membership Number"),
        max_length=20,
        validators=[MinLengthValidator(5)],
        unique=True,
        blank=True,
        null=True
    )
    
    # Address Information
    address_line1 = models.CharField(
        verbose_name=_("Address Line 1"),
        max_length=255,
        blank=True
    )
    address_line2 = models.CharField(
        verbose_name=_("Address Line 2"),
        max_length=255,
        blank=True
    )
    city = models.CharField(
        verbose_name=_("City/Town"),
        max_length=100,
        blank=True
    )
    county = models.CharField(
        verbose_name=_("County"),
        max_length=100,
        blank=True
    )
    postal_code = models.CharField(
        verbose_name=_("Postal Code"),
        max_length=20,
        blank=True
    )
    
    # Emergency Contact
    emergency_contact_name = models.CharField(
        verbose_name=_("Emergency Contact Name"),
        max_length=255,
        blank=True
    )
    emergency_contact_phone = PhoneNumberField(
        verbose_name=_("Emergency Contact Phone"),
        blank=True,
        null=True,
        region="KE"
    )
    
    # Preferences
    email_notifications = models.BooleanField(
        verbose_name=_("Receive Email Notifications"),
        default=True
    )
    sms_notifications = models.BooleanField(
        verbose_name=_("Receive SMS Notifications"),
        default=False
    )
    
    preferred_language = models.CharField(
        verbose_name=_("Preferred Language"),
        max_length=10,
        choices=(
            ('en', 'English'),
            ('sw', 'Kiswahili'),
        ),
        default='en'
    )
    
    # Metadata
    date_joined = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    last_active = models.DateTimeField(blank=True, null=True)
    
    # KYC/Document Verification
    id_number = models.CharField(
        verbose_name=_("National ID Number"),
        max_length=20,
        blank=True
    )
    id_verified = models.BooleanField(default=False)
    kyc_completed = models.BooleanField(default=False)
    kyc_verified_at = models.DateTimeField(blank=True, null=True)
    
    # Security
    two_factor_enabled = models.BooleanField(default=False)
    is_banned = models.BooleanField(default=False)
    banned_until = models.DateTimeField(blank=True, null=True)
    ban_reason = models.TextField(blank=True)
    
    # Admin Notes
    admin_notes = models.TextField(blank=True)
    
    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email', 'username']),
            models.Index(fields=['membership_number']),
            models.Index(fields=['is_member', 'membership_type']),
        ]
    
    def __str__(self):
        if self.get_full_name():
            return f"{self.get_full_name()} ({self.email or self.username})"
        return self.email or self.username
    
    def get_full_name(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.email or self.username
    
    def get_short_name(self):
        return self.first_name or self.email or self.username
    
    def get_membership_display(self):
        return dict(self.MEMBERSHIP_TYPES).get(self.membership_type, 'Unknown')
    
    @property
    def is_approver(self):
        """Check if user is in any approver group"""
        return self.groups.filter(name__in=['Level 1 Approvers', 'Level 2 Approvers']).exists()
    
    @property
    def approval_level(self):
        """Get user's approval level if they are an approver"""
        if self.groups.filter(name='Level 2 Approvers').exists():
            return 2
        elif self.groups.filter(name='Level 1 Approvers').exists():
            return 1
        return None
    
    @property
    def full_address(self):
        """Return formatted full address"""
        parts = [self.address_line1, self.address_line2, self.city, self.county]
        return ', '.join(filter(None, parts))
    
    def save(self, *args, **kwargs):
        # Auto-set is_member based on membership_type
        if self.membership_type in ['regular', 'senior', 'honorary', 'staff']:
            self.is_member = True
        else:
            self.is_member = False
        
        # Auto-generate membership number for new members
        if self.is_member and not self.membership_number:
            import random
            year = self.date_joined.year if self.date_joined else 2024
            self.membership_number = f"UW{year}{random.randint(100000, 999999)}"
        
        super().save(*args, **kwargs)