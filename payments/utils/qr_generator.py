import qrcode
import base64
from io import BytesIO
from django.conf import settings
import json

def generate_payment_qr(payment, request):
    """
    Generate QR code for a payment with member information
    Returns base64 encoded image for embedding in HTML
    """
    # Build payment URL with member info
    payment_url = f"{settings.SITE_URL}/payments/member-pay/{payment.uuid}/"
    
    # Add member info as query parameters if available
    if payment.reference_type == 'member' and payment.member_registration:
        payment_url += f"?reg={payment.member_registration}&name={payment.member_name}"
    
    # Create QR code
    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=5,
        error_correction=qrcode.constants.ERROR_CORRECT_H
    )
    qr.add_data(payment_url)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64 for HTML embedding
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return qr_base64

def generate_member_qr(member_name, member_registration, request):
    """
    Generate a QR code for a member that can be used for quick payments
    This can be printed on membership cards
    """
    # Create payment URL with pre-filled member info
    payment_url = f"{settings.SITE_URL}/payments/member-pay/?reg={member_registration}&name={member_name}"
    
    # Create QR code with member's info
    qr = qrcode.QRCode(
        version=2,  # Slightly larger for more data
        box_size=10,
        border=5,
        error_correction=qrcode.constants.ERROR_CORRECT_H
    )
    qr.add_data(payment_url)
    qr.make(fit=True)
    
    # Create image with member name as label
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return {
        'qr_code': qr_base64,
        'member_name': member_name,
        'member_registration': member_registration,
        'payment_url': payment_url
    }

def generate_donation_qr(amount=None, campaign=None):
    """
    Generate a QR code for donation campaigns
    Can be printed on posters for events
    """
    # Build URL with optional amount
    if amount:
        payment_url = f"{settings.SITE_URL}/payments/donate/?amount={amount}"
    else:
        payment_url = f"{settings.SITE_URL}/payments/donate/"
    
    if campaign:
        payment_url += f"&campaign={campaign}"
    
    qr = qrcode.QRCode(
        version=2,
        box_size=10,
        border=5
    )
    qr.add_data(payment_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return {
        'qr_code': qr_base64,
        'amount': amount,
        'campaign': campaign,
        'payment_url': payment_url
    }