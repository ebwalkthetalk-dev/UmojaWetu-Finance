from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from .models import EventRegistration
import logging
import qrcode
from io import BytesIO
from django.core.files.base import ContentFile
import base64

logger = logging.getLogger(__name__)

def generate_ticket_qr(registration):
    """Generate QR code for event ticket"""
    try:
        # Create QR code with registration number
        qr_data = f"{settings.SITE_URL}/events/checkin/{registration.registration_number}/"
        
        qr = qrcode.QRCode(
            version=1,
            box_size=10,
            border=5,
            error_correction=qrcode.constants.ERROR_CORRECT_H
        )
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Save to bytes
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        
        # Save to registration
        filename = f"ticket_{registration.registration_number}.png"
        registration.qr_ticket.save(filename, ContentFile(buffer.getvalue()), save=True)
        
        return True
    except Exception as e:
        logger.error(f"Failed to generate QR for {registration.registration_number}: {str(e)}")
        return False

def send_ticket_email(registration):
    """Send ticket email with QR code to attendee"""
    try:
        # Generate QR code if not exists
        if not registration.qr_ticket:
            generate_ticket_qr(registration)
        
        # Prepare context
        context = {
            'registration': registration,
            'site_url': settings.SITE_URL,
        }
        
        # Render email templates
        html_message = render_to_string('emails/event_ticket.html', context)
        plain_message = strip_tags(html_message)
        
        # Determine subject based on event
        subject = f"🎟️ Your Ticket for {registration.event.title}"
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[registration.attendee_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Ticket email sent to {registration.attendee_email} for {registration.registration_number}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send ticket email: {str(e)}")
        return False

def send_bulk_ticket_emails(event_id):
    """Send ticket emails to all confirmed registrations for an event"""
    from .models import Event, EventRegistration
    
    try:
        event = Event.objects.get(id=event_id)
        registrations = EventRegistration.objects.filter(
            event=event,
            status='confirmed'
        )
        
        success_count = 0
        for reg in registrations:
            if send_ticket_email(reg):
                success_count += 1
        
        return {
            'success': True,
            'total': registrations.count(),
            'sent': success_count
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }