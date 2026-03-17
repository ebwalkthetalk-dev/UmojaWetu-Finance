from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from payments.models import Service, Payment
import uuid

User = get_user_model()

class EventCategory(models.Model):
    """Categories for events like Cultural, Sports, Workshop etc."""
    
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(
        max_length=50, 
        help_text="Font Awesome icon class", 
        default="fa-calendar"
    )
    color = models.CharField(
        max_length=20, 
        help_text="Bootstrap color class", 
        default="primary"
    )
    
    class Meta:
        verbose_name_plural = "Event categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name

class Event(models.Model):
    """Community events that can have ticketing"""

    # Status choices
    EVENT_STATUS = (
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    )
    
    # Venue type choices
    VENUE_TYPES = (
        ('physical', 'Physical Location'),
        ('virtual', 'Virtual/Online'),
        ('hybrid', 'Hybrid'),
    )
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(
        EventCategory, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='events'
    )
    
    # Description
    summary = models.CharField(
        max_length=300, 
        help_text="Brief description for cards"
    )
    description = models.TextField(help_text="Full event description")
    
    # Images
    featured_image = models.ImageField(
        upload_to='community_events/featured/%Y/%m/', 
        blank=True, 
        null=True
    )
    gallery_images = models.JSONField(
        default=list, 
        blank=True, 
        help_text="List of image URLs"
    )
    
    # Date & Time
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    registration_deadline = models.DateTimeField(null=True, blank=True)
    
    # Venue
    venue_type = models.CharField(
        max_length=20, 
        choices=VENUE_TYPES, 
        default='physical'
    )
    venue_name = models.CharField(max_length=200, blank=True)
    venue_address = models.TextField(blank=True)
    venue_city = models.CharField(max_length=100, blank=True)
    venue_map_link = models.URLField(blank=True, help_text="Google Maps link")
    
    # Virtual event
    virtual_link = models.URLField(
        blank=True, 
        help_text="Zoom/Teams/Google Meet link"
    )
    virtual_platform = models.CharField(max_length=100, blank=True)
    
    # Ticketing
    has_ticketing = models.BooleanField(default=True)
    ticket_service = models.ForeignKey(
        Service, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        help_text="Linked payment service for tickets"
    )
    max_attendees = models.IntegerField(
        default=0, 
        help_text="0 for unlimited"
    )
    current_attendees = models.IntegerField(default=0)
    
    # Pricing based on your reference types
    sponsor_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Price for Sponsors (AGS26)"
    )
    wawakilishi_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Price for Wawakilishi (AGW26)"
    )
    member_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Price for Members (AGM26)"
    )
    volunteer_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Price for Volunteers & Others (AGO26)"
    )
    general_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="General public price"
    )
    
    # Status
    status = models.CharField(
        max_length=20, 
        choices=EVENT_STATUS, 
        default='draft'
    )
    is_featured = models.BooleanField(default=False)
    
    # Organizer
    organizer_name = models.CharField(max_length=200, blank=True)
    organizer_email = models.EmailField(blank=True)
    organizer_phone = models.CharField(max_length=20, blank=True)
    organizer_website = models.URLField(blank=True)
    
    # Timestamps - YOU'RE MISSING THESE!
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-is_featured', 'start_date']
        indexes = [
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_upcoming(self):
        return self.start_date > timezone.now() and self.status == 'published'
    
    @property
    def is_past(self):
        return self.end_date < timezone.now()
    
    @property
    def available_spots(self):
        if self.max_attendees == 0:
            return -1  # Unlimited
        return max(0, self.max_attendees - self.current_attendees)
    
    @property
    def is_sold_out(self):
        if self.max_attendees == 0:
            return False
        return self.current_attendees >= self.max_attendees
    
    def get_price_for_reference(self, reference_type):
        """Get price based on user's reference type"""
        price_map = {
            'sponsor': self.sponsor_price,
            'wawakilishi': self.wawakilishi_price,
            'member': self.member_price,
            'volunteer': self.volunteer_price,
        }
        return price_map.get(reference_type, self.general_price)

class EventRegistration(models.Model):
    """Track event registrations/ticket purchases"""
    
    REGISTRATION_STATUS = (
        ('pending', 'Pending Payment'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('attended', 'Attended'),
        ('no_show', 'No Show'),
    )
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    registration_number = models.CharField(max_length=50, unique=True, blank=True)
    event = models.ForeignKey(
        Event, 
        on_delete=models.CASCADE, 
        related_name='registrations'
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='event_registrations'
    )
    
    # Attendee info
    attendee_name = models.CharField(max_length=200)
    attendee_email = models.EmailField()
    attendee_phone = models.CharField(max_length=20, blank=True)  # Already has blank=True?)
    
    # Reference type (from your system)
    reference_type = models.CharField(
        max_length=20, 
        blank=True, 
        help_text="sponsor/wawakilishi/member/volunteer"
    )
    
    # Ticket details
    quantity = models.IntegerField(default=1)
    ticket_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Payment link
    payment = models.ForeignKey(
        'payments.Payment', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # QR ticket
    qr_ticket = models.ImageField(
        upload_to='event_tickets/%Y/%m/', 
        blank=True, 
        null=True
    )
    checked_in = models.BooleanField(default=False)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, 
        choices=REGISTRATION_STATUS, 
        default='pending'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event', 'status']),
            models.Index(fields=['registration_number']),
        ]
    
    def __str__(self):
        return f"{self.attendee_name} - {self.event.title}"
    
    def save(self, *args, **kwargs):
        if not self.registration_number:
            # Generate registration number: EVT-YYYYMMDD-XXXX
            date_str = timezone.now().strftime('%Y%m%d')
            last_reg = EventRegistration.objects.filter(
                registration_number__startswith=f'EVT-{date_str}'
            ).order_by('-registration_number').first()
            
            if last_reg:
                last_num = int(last_reg.registration_number.split('-')[-1])
                new_num = str(last_num + 1).zfill(4)
            else:
                new_num = '0001'
            
            self.registration_number = f'EVT-{date_str}-{new_num}'
        
        super().save(*args, **kwargs)