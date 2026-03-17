from django.contrib import admin
from .models import EventCategory, Event, EventRegistration

@admin.register(EventCategory)
class EventCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'icon', 'color']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'description']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description', 'icon', 'color')
        }),
    )


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'start_date', 'status', 'is_featured', 'current_attendees', 'get_checkin_count']
    list_filter = ['status', 'is_featured', 'category', 'venue_type']
    search_fields = ['title', 'summary', 'organizer_name']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'published_at', 'current_attendees', 'get_checkin_count']
    date_hierarchy = 'start_date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('uuid', 'title', 'slug', 'category', 'summary', 'description')
        }),
        ('Images', {
            'fields': ('featured_image', 'gallery_images'),
            'classes': ('collapse',)
        }),
        ('Date & Time', {
            'fields': ('start_date', 'end_date', 'registration_deadline')
        }),
        ('Venue', {
            'fields': ('venue_type', 'venue_name', 'venue_address', 'venue_city', 'venue_map_link')
        }),
        ('Virtual Event', {
            'fields': ('virtual_platform', 'virtual_link'),
            'classes': ('collapse',)
        }),
        ('Ticketing', {
            'fields': ('has_ticketing', 'ticket_service', 'max_attendees', 'current_attendees')
        }),
        ('Pricing (by reference type)', {
            'fields': ('sponsor_price', 'wawakilishi_price', 'member_price', 
                      'volunteer_price', 'general_price'),
        }),
        ('Organizer', {
            'fields': ('organizer_name', 'organizer_email', 'organizer_phone', 'organizer_website')
        }),
        ('Status', {
            'fields': ('status', 'is_featured', 'published_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['publish_events', 'feature_events', 'duplicate_event']
    
    def get_checkin_count(self, obj):
        """Display check-in count in admin list"""
        checked = obj.registrations.filter(checked_in=True).count()
        total = obj.registrations.filter(status='confirmed').count()
        if total > 0:
            percentage = int((checked / total) * 100)
            return f"{checked}/{total} ({percentage}%)"
        return "0/0"
    get_checkin_count.short_description = "Check-ins"
    
    def publish_events(self, request, queryset):
        """Action to publish selected events"""
        updated = queryset.update(status='published', published_at=timezone.now())
        self.message_user(request, f"{updated} event(s) published.")
    publish_events.short_description = "Publish selected events"
    
    def feature_events(self, request, queryset):
        """Action to feature selected events"""
        updated = queryset.update(is_featured=True)
        self.message_user(request, f"{updated} event(s) marked as featured.")
    feature_events.short_description = "Mark as featured"
    
    def duplicate_event(self, request, queryset):
        """Action to duplicate selected events"""
        for event in queryset:
            event.pk = None
            event.uuid = None
            event.title = f"{event.title} (Copy)"
            event.slug = f"{event.slug}-copy"
            event.status = 'draft'
            event.save()
        self.message_user(request, f"{queryset.count()} event(s) duplicated.")
    duplicate_event.short_description = "Duplicate selected events"


@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = [
        'registration_number', 'attendee_name', 'event', 
        'status', 'reference_type', 'total_amount', 
        'checked_in', 'checked_in_at', 'created_at'
    ]
    list_filter = ['status', 'reference_type', 'checked_in', 'event']
    search_fields = ['registration_number', 'attendee_name', 'attendee_email']
    readonly_fields = ['uuid', 'registration_number', 'created_at', 'updated_at', 'checked_in_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Registration Information', {
            'fields': ('uuid', 'registration_number', 'event', 'status')
        }),
        ('Attendee Information', {
            'fields': ('attendee_name', 'attendee_email', 'attendee_phone', 'reference_type')
        }),
        ('Ticket Details', {
            'fields': ('quantity', 'ticket_price', 'total_amount')
        }),
        ('Payment', {
            'fields': ('payment',)
        }),
        ('Check-in', {
            'fields': ('checked_in', 'checked_in_at'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_attended', 'mark_as_no_show', 'resend_ticket']
    
    def mark_as_attended(self, request, queryset):
        """Mark selected registrations as attended"""
        updated = queryset.update(checked_in=True, checked_in_at=timezone.now(), status='attended')
        self.message_user(request, f"{updated} registration(s) marked as attended.")
    mark_as_attended.short_description = "Mark as attended"
    
    def mark_as_no_show(self, request, queryset):
        """Mark selected registrations as no show"""
        updated = queryset.update(status='no_show')
        self.message_user(request, f"{updated} registration(s) marked as no show.")
    mark_as_no_show.short_description = "Mark as no show"
    
    def resend_ticket(self, request, queryset):
        """Resend ticket email"""
        from .utils import send_ticket_email
        success = 0
        for reg in queryset:
            if send_ticket_email(reg):
                success += 1
        self.message_user(request, f"Tickets resent to {success} attendee(s).")
    resend_ticket.short_description = "Resend ticket email"