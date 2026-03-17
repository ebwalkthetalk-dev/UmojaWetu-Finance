from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.conf import settings
from django.urls import reverse
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Service, Payment, REFERENCE_TYPES
from .forms import DonationForm, ServicePaymentForm
import stripe
import json
import uuid
from django.db.models import Sum, Count, Q
from datetime import timedelta
import csv

# Stripe configuration
stripe.api_key = settings.STRIPE_SECRET_KEY

@login_required
def service_list(request):
    """Display all available services for payment"""
    services = Service.objects.filter(is_active=True)
    return render(request, 'payments/service_list.html', {
        'services': services
    })

@login_required
def service_detail(request, service_id):
    """Display details of a specific service and payment form"""
    service = get_object_or_404(Service, id=service_id, is_active=True)
    
    if request.method == 'POST':
        form = ServicePaymentForm(service, request.POST)
        if form.is_valid():
            # Store payment details in session with member fields
            request.session['payment_data'] = {
                'service_id': service.id,
                'quantity': form.cleaned_data['quantity'],
                'first_name': form.cleaned_data['first_name'],
                'last_name': form.cleaned_data['last_name'],
                'email': form.cleaned_data['email'],
                'phone': form.cleaned_data.get('phone', ''),
                'reference_type': form.cleaned_data['reference_type'],
                'member_name': form.cleaned_data.get('member_name', ''),
                'member_registration': form.cleaned_data.get('member_registration', ''),
                'amount': float(service.price * form.cleaned_data['quantity']),
                'description': f"{service.name} x {form.cleaned_data['quantity']}"
            }
            
            # Redirect to payment processing
            return redirect('payments:process_payment')
    else:
        form = ServicePaymentForm(service)
    
    return render(request, 'payments/service_detail.html', {
        'service': service,
        'form': form
    })

@login_required
def donation_page(request):
    """Handle donation payments with custom amount"""
    if request.method == 'POST':
        form = DonationForm(request.POST)
        if form.is_valid():
            amount = form.get_amount()
            
            # Store payment details in session with member fields
            request.session['payment_data'] = {
                'service_type': 'donation',
                'amount': float(amount),
                'first_name': form.cleaned_data['first_name'],
                'last_name': form.cleaned_data['last_name'],
                'email': form.cleaned_data['email'],
                'phone': form.cleaned_data.get('phone', ''),
                'reference_type': form.cleaned_data['reference_type'],
                'member_name': form.cleaned_data.get('member_name', ''),
                'member_registration': form.cleaned_data.get('member_registration', ''),
                'is_anonymous': form.cleaned_data['is_anonymous'],
                'newsletter_opt_in': form.cleaned_data['newsletter_opt_in'],
                'description': f"Donation of £{amount}"
            }
            
            # Redirect to payment processing
            return redirect('payments:process_payment')
    else:
        form = DonationForm()
    
    return render(request, 'payments/donation.html', {
        'form': form
    })

@login_required
def process_payment(request):
    """Process payment using Stripe (handles both card and PayPal)"""
    payment_data = request.session.get('payment_data')
    
    if not payment_data:
        messages.error(request, 'Payment session expired. Please try again.')
        return redirect('payments:service_list')
    
    # Stripe handles both card and PayPal - no need to check payment_method
    return stripe_payment(request, payment_data)

@login_required
def stripe_payment(request, payment_data):
    """Handle Stripe payment processing (supports cards and PayPal)"""
    try:
        # Create a PaymentIntent with Stripe
        intent = stripe.PaymentIntent.create(
            amount=int(payment_data['amount'] * 100),  # Convert to pence/cents
            currency='gbp',
            payment_method_types=['card', 'paypal'],  # Include PayPal!
            metadata={
                'name': f"{payment_data['first_name']} {payment_data['last_name']}",
                'email': payment_data['email'],
                'reference_type': payment_data.get('reference_type', 'volunteer'),
                'member_name': payment_data.get('member_name', ''),
                'member_registration': payment_data.get('member_registration', ''),
                'description': payment_data.get('description', 'Payment')
            }
        )
        
        # Create payment record in database with all fields - FIXED SYNTAX ERROR
        payment = Payment.objects.create(
            transaction_id=intent.id,
            payer_name=f"{payment_data['first_name']} {payment_data['last_name']}",
            payer_email=payment_data['email'],
            payer_phone=payment_data.get('phone', ''),
            reference_type=payment_data.get('reference_type', 'volunteer'),
            member_name=payment_data.get('member_name', '') or '',
            member_registration=payment_data.get('member_registration', '') or '',
            amount=payment_data['amount'],
            currency='GBP',
            payment_method='stripe',
            status='pending',
            description=payment_data.get('description', ''),
            metadata=payment_data
        )
        
        # Store payment ID in session
        request.session['payment_id'] = payment.id
        
        return render(request, 'payments/stripe_payment.html', {
            'client_secret': intent.client_secret,
            'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
            'amount': payment_data['amount'],
            'payment': payment
        })
        
    except Exception as e:
        messages.error(request, f'Payment error: {str(e)}')
        return redirect('payments:service_list')

@csrf_exempt
def stripe_webhook(request):
    """Handle Stripe webhook events"""
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        return HttpResponse(status=400)
    
    # Handle the event
    if event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        # Update payment status in database
        try:
            payment = Payment.objects.get(transaction_id=payment_intent['id'])
            payment.status = 'completed'
            payment.completed_at = timezone.now()
            payment.save()
            
            # Send receipt email (we'll implement this later)
            # send_payment_receipt(payment)
            
        except Payment.DoesNotExist:
            return HttpResponse(status=404)
    
    return HttpResponse(status=200)

@login_required
def payment_success(request):
    """Display payment success page"""
    payment_id = request.session.get('payment_id')
    payment = None
    
    if payment_id:
        try:
            payment = Payment.objects.get(id=payment_id)
        except Payment.DoesNotExist:
            pass
    
    # Clear the session data
    if 'payment_data' in request.session:
        del request.session['payment_data']
    if 'payment_id' in request.session:
        del request.session['payment_id']
    
    return render(request, 'payments/payment_success.html', {
        'payment': payment
    })

@login_required
def payment_cancel(request):
    """Display payment cancellation page"""
    # Clear the session data
    if 'payment_data' in request.session:
        del request.session['payment_data']
    if 'payment_id' in request.session:
        del request.session['payment_id']
    
    return render(request, 'payments/payment_cancel.html')

@login_required
def payment_history(request):
    """Display user's payment history"""
    payments = Payment.objects.filter(user=request.user).order_by('-created_at')
    
    # Calculate totals for the summary
    payments_total = sum(p.amount for p in payments if p.amount)
    completed_count = payments.filter(status='completed').count()
    
    return render(request, 'payments/payment_history.html', {
        'payments': payments,
        'payments_total': payments_total,
        'completed_count': completed_count,
    })

@login_required
def payment_reports(request):
    """Comprehensive payment reporting dashboard"""
    
    # Only allow superusers or staff to access reports
    if not request.user.is_superuser and not request.user.is_staff:
        messages.error(request, "You don't have permission to access reports.")
        return redirect('payments:service_list')
    
    # Get filter parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    reference_filter = request.GET.get('reference_type', '')
    status_filter = request.GET.get('status', '')
    
    # Base queryset
    payments = Payment.objects.all()
    
    # Apply filters
    if start_date:
        payments = payments.filter(created_at__date__gte=start_date)
    if end_date:
        payments = payments.filter(created_at__date__lte=end_date)
    if reference_filter:
        payments = payments.filter(reference_type=reference_filter)
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    # Summary statistics
    total_payments = payments.count()
    total_amount = payments.aggregate(total=Sum('amount'))['total'] or 0
    completed_payments = payments.filter(status='completed').count()
    completed_amount = payments.filter(status='completed').aggregate(total=Sum('amount'))['total'] or 0
    pending_payments = payments.filter(status='pending').count()
    
    # Breakdown by reference type
    reference_breakdown = []
    for ref_type, ref_label in REFERENCE_TYPES:
        ref_payments = payments.filter(reference_type=ref_type)
        count = ref_payments.count()
        amount = ref_payments.aggregate(total=Sum('amount'))['total'] or 0
        if count > 0:
            reference_breakdown.append({
                'type': ref_type,
                'label': ref_label,
                'count': count,
                'amount': amount,
                'average': amount / count
            })
    
    # Recent payments (last 50)
    recent_payments = payments.order_by('-created_at')[:50]
    
    # Monthly summary for chart
    last_6_months = timezone.now() - timedelta(days=180)
    monthly_data = Payment.objects.filter(
        created_at__gte=last_6_months,
        status='completed'
    ).extra({
        'month': "strftime('%%Y-%%m', created_at)"
    }).values('month').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('month')
    
    context = {
        'total_payments': total_payments,
        'total_amount': total_amount,
        'completed_payments': completed_payments,
        'completed_amount': completed_amount,
        'pending_payments': pending_payments,
        'reference_breakdown': reference_breakdown,
        'recent_payments': recent_payments,
        'monthly_data': list(monthly_data),
        'REFERENCE_TYPES': REFERENCE_TYPES,
        'filters': {
            'start_date': start_date,
            'end_date': end_date,
            'reference_type': reference_filter,
            'status': status_filter,
        }
    }
    
    return render(request, 'payments/payment_reports.html', context)

@login_required
def export_payments_csv(request):
    """Export filtered payments to CSV"""
    
    if not request.user.is_superuser and not request.user.is_staff:
        return HttpResponse("Unauthorized", status=401)
    
    # Get filters from request
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    reference_filter = request.GET.get('reference_type', '')
    status_filter = request.GET.get('status', '')
    
    # Filter payments
    payments = Payment.objects.all().order_by('-created_at')
    
    if start_date:
        payments = payments.filter(created_at__date__gte=start_date)
    if end_date:
        payments = payments.filter(created_at__date__lte=end_date)
    if reference_filter:
        payments = payments.filter(reference_type=reference_filter)
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="umojawetu_payments_{timezone.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Date', 'Transaction ID', 'Payer Name', 'Payer Email',
        'Reference Type', 'Member Name', 'Member Registration',
        'Amount', 'Currency', 'Status', 'Payment Method'
    ])
    
    for payment in payments:
        writer.writerow([
            payment.created_at.strftime('%Y-%m-%d %H:%M'),
            payment.transaction_id,
            payment.payer_name,
            payment.payer_email,
            payment.get_reference_type_display(),
            payment.member_name,
            payment.member_registration,
            payment.amount,
            payment.currency,
            payment.get_status_display(),
            payment.get_payment_method_display(),
        ])
    
    return response