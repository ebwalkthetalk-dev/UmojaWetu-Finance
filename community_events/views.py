from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.admin.views.decorators import staff_member_required
from .models import Event, EventCategory, EventRegistration
from .utils import send_ticket_email, generate_ticket_qr
import json
import sys  # Add this import

# ==================== PUBLIC EVENT VIEWS ====================

def event_list(request):
    """Display all upcoming events with filters"""
    
    # Get filter parameters
    category_slug = request.GET.get('category')
    search_query = request.GET.get('q', '')
    view_type = request.GET.get('view', 'grid')  # grid or list
    
    # Base queryset - only published and upcoming events
    events = Event.objects.filter(
        status='published',
        start_date__gte=timezone.now()
    ).select_related('category')
    
    # Apply category filter
    if category_slug:
        events = events.filter(category__slug=category_slug)
    
    # Apply search filter
    if search_query:
        events = events.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(venue_city__icontains=search_query)
        )
    
    # Get categories with event counts
    categories = EventCategory.objects.annotate(
        event_count=Count('events', filter=Q(events__status='published', events__start_date__gte=timezone.now()))
    ).filter(event_count__gt=0)
    
    # Featured event (first featured event)
    featured_event = events.filter(is_featured=True).first()
    
    # Pagination
    paginator = Paginator(events, 9)  # 9 events per page
    page_number = request.GET.get('page')
    page_events = paginator.get_page(page_number)
    
    context = {
        'events': page_events,
        'categories': categories,
        'featured_event': featured_event,
        'view_type': view_type,
        'current_category': category_slug,
        'search_query': search_query,
        'is_paginated': paginator.num_pages > 1,
    }
    
    return render(request, 'community_events/event_list.html', context)


def event_detail(request, slug):
    """Display single event details"""
    event = get_object_or_404(Event, slug=slug, status='published')
    
    # Check if user already registered
    user_registration = None
    if request.user.is_authenticated:
        user_registration = EventRegistration.objects.filter(
            event=event,
            attendee_email=request.user.email
        ).first()
    
    # Calculate price for current user based on reference type
    user_price = None
    if request.user.is_authenticated:
        # Determine user's reference type (you'll need to get this from user profile)
        ref_type = getattr(request.user, 'reference_type', None)
        if ref_type:
            user_price = event.get_price_for_reference(ref_type)
    
    # Similar events (same category, upcoming)
    similar_events = Event.objects.filter(
        status='published',
        category=event.category,
        start_date__gte=timezone.now()
    ).exclude(id=event.id)[:3]
    
    # Check if registration is still open
    registration_open = True
    if event.registration_deadline and event.registration_deadline < timezone.now():
        registration_open = False
    if event.is_sold_out:
        registration_open = False
    
    context = {
        'event': event,
        'user_registration': user_registration,
        'similar_events': similar_events,
        'registration_open': registration_open,
        'user_price': user_price,
    }
    
    return render(request, 'community_events/event_detail.html', context)


# ==================== REGISTRATION VIEWS ====================

@login_required
def event_register(request, slug):
    """Handle event registration"""
    event = get_object_or_404(Event, slug=slug, status='published')
    
    # Check if event is sold out
    if event.is_sold_out:
        messages.error(request, 'Sorry, this event is sold out.')
        return redirect('community_events:event_detail', slug=slug)
    
    # Check if already registered
    existing = EventRegistration.objects.filter(
        event=event,
        attendee_email=request.user.email
    ).first()
    
    if existing and existing.status == 'confirmed':
        messages.info(request, 'You are already registered for this event.')
        return redirect('community_events:event_detail', slug=slug)
    
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        
        # Validate quantity doesn't exceed available spots
        if event.max_attendees > 0:
            available = event.max_attendees - event.current_attendees
            if quantity > available:
                messages.error(request, f'Sorry, only {available} spot(s) available.')
                return redirect('community_events:event_register', slug=slug)
        
        # Determine price based on user's reference type
        price = event.general_price
        reference_type = 'volunteer'
        
        if request.user.is_authenticated:
            # Check user's reference type
            ref_type = getattr(request.user, 'reference_type', None)
            if ref_type:
                # Get the appropriate price for this reference type
                price_map = {
                    'sponsor': event.sponsor_price,
                    'wawakilishi': event.wawakilishi_price,
                    'member': event.member_price,
                    'volunteer': event.volunteer_price,
                }
                price = price_map.get(ref_type, event.general_price)
                reference_type = ref_type
        
        total = price * quantity if price else 0
        
        # Get phone number safely - ensure it's a string, never None
        phone_number = getattr(request.user, 'phone_number', '')
        
        # Handle PhoneNumber objects (convert to string)
        if phone_number and not isinstance(phone_number, str):
            try:
                phone_number = str(phone_number)
            except:
                phone_number = ''
        
        # Ensure it's never None - use empty string as fallback
        if phone_number is None:
            phone_number = ''
        
        # Create registration
        registration = EventRegistration.objects.create(
            event=event,
            user=request.user,
            attendee_name=request.user.get_full_name() or request.user.username,
            attendee_email=request.user.email,
            attendee_phone=phone_number,  # Now guaranteed to be a string (not None)
            reference_type=reference_type,
            quantity=quantity,
            ticket_price=price or 0,
            total_amount=total,
            status='pending'
        )
        
        if total == 0:
            # Free event - confirm immediately
            registration.status = 'confirmed'
            registration.save()
            event.current_attendees += quantity
            event.save()
            
            # Generate QR and send email for free event
            generate_ticket_qr(registration)
            send_ticket_email(registration)
            
            messages.success(request, 'Registration confirmed! You are registered for this event.')
            return redirect('community_events:event_detail', slug=slug)
        else:
            # Paid event - redirect to payment
            request.session['event_registration_id'] = registration.id
            return redirect('community_events:event_payment', slug=slug)
    
    return render(request, 'community_events/event_register.html', {
        'event': event
    })


@login_required
def event_payment(request, slug):
    """Handle payment for event registration"""
    event = get_object_or_404(Event, slug=slug)
    registration_id = request.session.get('event_registration_id')
    
    if not registration_id:
        messages.error(request, 'Registration session expired.')
        return redirect('community_events:event_detail', slug=slug)
    
    try:
        registration = EventRegistration.objects.get(id=registration_id)
    except EventRegistration.DoesNotExist:
        messages.error(request, 'Registration not found.')
        return redirect('community_events:event_detail', slug=slug)
    
    # Get phone number and convert to string if it's a PhoneNumber object
    phone_number = getattr(request.user, 'phone_number', '')
    if phone_number and hasattr(phone_number, '__str__'):
        phone_number = str(phone_number)
    
        # Get membership number (convert to string if needed)
    membership_number = getattr(request.user, 'membership_number', '')
    if membership_number and hasattr(membership_number, '__str__'):
        membership_number = str(membership_number)
    else:
        membership_number = ''  # Ensure it's never None
    
    # DEBUG: Print the phone value
    print(f"DEBUG - Phone number value: '{phone_number}'", file=sys.stderr)
    print(f"DEBUG - Phone number type: {type(phone_number)}", file=sys.stderr)
    print(f"DEBUG - Phone is None? {phone_number is None}", file=sys.stderr)
    
    # Create payment data for your existing payment system
    payment_data = {
        'service_type': 'event_ticket',
        'event_id': event.id,
        'event_title': event.title,
        'quantity': registration.quantity,
        'amount': float(registration.total_amount),
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
        'phone': phone_number,  # Now a string
        'reference_type': registration.reference_type,
        'member_name': request.user.get_full_name(),
        'member_registration': membership_number,  # Now a string if it exists
        'description': f"{event.title} - {registration.quantity} ticket(s)"
    }
    
    # DEBUG: Print payment data phone value
    print(f"DEBUG - Payment data phone: '{payment_data.get('phone', 'NOT FOUND')}'", file=sys.stderr)
    print(f"DEBUG - Payment data phone type: {type(payment_data.get('phone', ''))}", file=sys.stderr)
    
    # Store in session for payment system
    request.session['payment_data'] = payment_data
    request.session['return_to'] = f'/community_events/confirmation/{registration.uuid}/'
    
    return redirect('payments:process_payment')


def payment_confirmation(request, registration_uuid):
    """Confirm registration after successful payment"""
    registration = get_object_or_404(EventRegistration, uuid=registration_uuid)
    
    # Update registration status
    registration.status = 'confirmed'
    registration.save()
    
    # Update event attendee count
    event = registration.event
    event.current_attendees += registration.quantity
    event.save()
    
    # Generate QR code and send email
    generate_ticket_qr(registration)
    send_ticket_email(registration)
    
    # Clear session
    if 'event_registration_id' in request.session:
        del request.session['event_registration_id']
    
    return render(request, 'community_events/confirmation.html', {
        'registration': registration
    })


@login_required
def my_tickets(request):
    """Display user's upcoming events/tickets"""
    # Upcoming events
    registrations = EventRegistration.objects.filter(
        user=request.user,
        status='confirmed',
        event__start_date__gte=timezone.now()
    ).select_related('event').order_by('event__start_date')
    
    # Past events
    past_registrations = EventRegistration.objects.filter(
        user=request.user,
        status='confirmed',
        event__end_date__lt=timezone.now()
    ).select_related('event').order_by('-event__end_date')[:5]
    
    context = {
        'registrations': registrations,
        'past_registrations': past_registrations,
    }
    
    return render(request, 'community_events/my_tickets.html', context)


# ==================== CHECK-IN VIEWS (STAFF ONLY) ====================

@staff_member_required
def event_checkin(request, event_id):
    """Mobile-friendly QR code check-in page"""
    event = get_object_or_404(Event, id=event_id)
    
    # Get check-in statistics
    total_registrations = event.registrations.filter(status='confirmed').count()
    checked_in_count = event.registrations.filter(checked_in=True).count()
    recent_checkins = event.registrations.filter(
        checked_in=True
    ).order_by('-checked_in_at')[:10]
    
    context = {
        'event': event,
        'total': total_registrations,
        'checked_in': checked_in_count,
        'recent_checkins': recent_checkins,
        'percentage': int((checked_in_count / total_registrations * 100)) if total_registrations > 0 else 0,
    }
    
    return render(request, 'community_events/checkin.html', context)


@csrf_exempt
@staff_member_required
def scan_qr_code(request, event_id):
    """API endpoint for QR code scanning"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            qr_data = data.get('qr_data', '')
            
            # Extract registration number from QR data
            if '/' in qr_data:
                registration_number = qr_data.split('/')[-1]
            else:
                registration_number = qr_data
            
            # Find the registration
            registration = EventRegistration.objects.get(
                registration_number=registration_number,
                event_id=event_id,
                status='confirmed'
            )
            
            # Check if already scanned
            if registration.checked_in:
                return JsonResponse({
                    'status': 'warning',
                    'message': f'{registration.attendee_name} already checked in at {registration.checked_in_at.strftime("%H:%M")}',
                    'attendee': registration.attendee_name
                })
            
            # Mark as checked in
            registration.checked_in = True
            registration.checked_in_at = timezone.now()
            registration.save()
            
            # Update event attendee count
            event = registration.event
            event.current_attendees = event.registrations.filter(checked_in=True).count()
            event.save()
            
            return JsonResponse({
                'status': 'success',
                'message': f'Welcome {registration.attendee_name}!',
                'attendee': registration.attendee_name,
                'time': registration.checked_in_at.strftime('%H:%M:%S'),
                'total_checked': event.registrations.filter(checked_in=True).count()
            })
            
        except EventRegistration.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid QR code - No matching registration found'
            }, status=404)
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Error: {str(e)}'
            }, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@staff_member_required
def checkin_stats(request, event_id):
    """Get real-time check-in statistics"""
    event = get_object_or_404(Event, id=event_id)
    
    total = event.registrations.filter(status='confirmed').count()
    checked = event.registrations.filter(checked_in=True).count()
    recent = event.registrations.filter(
        checked_in=True
    ).order_by('-checked_in_at')[:5].values(
        'attendee_name', 'checked_in_at', 'registration_number'
    )
    
    # Format recent check-ins for JSON response
    recent_list = []
    for r in recent:
        recent_list.append({
            'attendee_name': r['attendee_name'],
            'checked_in_at': r['checked_in_at'].strftime('%H:%M:%S') if r['checked_in_at'] else None,
            'registration_number': r['registration_number']
        })
    
    return JsonResponse({
        'total': total,
        'checked': checked,
        'percentage': int((checked / total * 100)) if total > 0 else 0,
        'recent': recent_list
    })