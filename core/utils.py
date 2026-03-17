from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger(__name__)

def send_request_submitted_email(request):
    """
    Send email notification to requester when request is submitted
    """
    try:
        recipient_email = request.requester_email
        subject = settings.REQUEST_SUBMITTED_SUBJECT
        
        # Prepare context for template
        context = {
            'request': request,
            'requester_name': request.requester_name,
            'site_url': settings.SITE_URL,
        }
        
        # Render HTML email
        html_message = render_to_string('emails/request_submitted.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Request submitted email sent to {recipient_email} for request {request.request_number}")
        return True
    except Exception as e:
        logger.error(f"Failed to send request submitted email: {str(e)}")
        return False

def send_approver_notification_email(approval):
    """
    Send email notification to approver when they have a pending approval
    """
    try:
        approver = approval.approver
        if not approver or not approver.email:
            logger.warning(f"No approver or email for approval {approval.id}")
            return False
        
        recipient_email = approver.email
        subject = settings.APPROVER_NOTIFICATION_SUBJECT
        
        # Prepare context for template
        context = {
            'request': approval.request,
            'approval': approval,
            'approver_name': approver.get_full_name() or approver.username,
            'site_url': settings.SITE_URL,
        }
        
        # Render HTML email
        html_message = render_to_string('emails/approver_notification.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Approver notification email sent to {recipient_email} for request {approval.request.request_number}")
        
        # Update notified_at timestamp
        approval.notified_at = timezone.now()
        approval.save(update_fields=['notified_at'])
        
        return True
    except Exception as e:
        logger.error(f"Failed to send approver notification email: {str(e)}")
        return False

def send_status_update_email(request, status_type, level=None, comments=None):
    """
    Send email notification to requester when request status changes
    
    status_type can be: 'approved', 'rejected', 'threshold_met', 'level_approved'
    """
    try:
        recipient_email = request.requester_email
        subject = settings.REQUEST_APPROVED_SUBJECT if status_type == 'approved' else settings.REQUEST_REJECTED_SUBJECT
        
        # Prepare context for template
        context = {
            'request': request,
            'requester_name': request.requester_name,
            'status': status_type,
            'level': level,
            'comments': comments,
            'site_url': settings.SITE_URL,
        }
        
        # Render HTML email
        html_message = render_to_string('emails/request_status_update.html', context)
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Status update email sent to {recipient_email} for request {request.request_number} - Status: {status_type}")
        return True
    except Exception as e:
        logger.error(f"Failed to send status update email: {str(e)}")
        return False