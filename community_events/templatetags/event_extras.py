from django import template
from ..models import Event

register = template.Library()

@register.filter
def get_price_for_user(event, user):
    """Get the appropriate ticket price for a user based on their reference type"""
    if not user.is_authenticated:
        return event.general_price or 0
    
    # Determine user's reference type - adjust this based on your user model
    ref_type = getattr(user, 'reference_type', None)
    
    price_map = {
        'sponsor': event.sponsor_price,
        'wawakilishi': event.wawakilishi_price,
        'member': event.member_price,
        'volunteer': event.volunteer_price,
    }
    
    price = price_map.get(ref_type, event.general_price)
    return price or 0