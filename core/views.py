from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.http import HttpResponse  # <-- ADD THIS LINE
from .models import Request, Approval
from .forms import RequestForm, ApprovalForm, CommentForm
from .utils import (
    send_request_submitted_email, 
    send_approver_notification_email,
    send_status_update_email
)

def submit_request(request):
    """
    View for submitting a new request (accessible to both members and non-members)
    Creates 6 approval records for the multi-level approval workflow
    """
    if request.method == 'POST':
        form = RequestForm(request.POST, request.FILES, user=request.user if request.user.is_authenticated else None)
        if form.is_valid():
            expense_request = form.save(commit=False)
            
            # Set IP and user agent
            expense_request.ip_address = request.META.get('REMOTE_ADDR')
            expense_request.user_agent = request.META.get('HTTP_USER_AGENT', '')
            
            # Set approval requirements - 6 total, 3 minimum
            expense_request.total_approvals_required = 6
            expense_request.minimum_approvals_required = 3
            expense_request.approvals_received = 0
            expense_request.rejections_received = 0
            expense_request.approval_threshold_met = False
            
            # Link to user if authenticated
            if request.user.is_authenticated:
                expense_request.user = request.user
            
            expense_request.save()
            
            # Create all 6 approval records with the specific approvers
            from django.contrib.auth.models import Group
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            # Map levels to groups and expected emails
            approval_mapping = [
                (1, 'Level 1 Approvers - Initial Review', 'approval1@umojawetu.com'),
                (2, 'Level 2 Approvers - Secondary Review', 'approval2@umojawetu.com'),
                (3, 'Level 3 Approvers - Team Lead', 'approval3@umojawetu.com'),
                (4, 'Level 4 Approvers - Department Manager', 'approval4@umojawetu.com'),
                (5, 'Level 5 Approvers - Finance Officer', 'approval5@umojawetu.com'),
                (6, 'Level 6 Approvers - Super Approver', 'supperapproval@umojawetu.com'),
            ]
            
            approvals_created = 0
            for level, group_name, email in approval_mapping:
                try:
                    # Try to find the specific user by email
                    approver = User.objects.get(email=email)
                    Approval.objects.create(
                        request=expense_request,
                        approver=approver,
                        level=level,
                        status='pending'
                    )
                    approvals_created += 1
                    print(f"✅ Created Level {level} approval for {email}")
                except User.DoesNotExist:
                    # Fallback to group if specific user not found
                    try:
                        group = Group.objects.get(name=group_name)
                        approvers = group.user_set.all()
                        if approvers.exists():
                            for approver in approvers:
                                Approval.objects.create(
                                    request=expense_request,
                                    approver=approver,
                                    level=level,
                                    status='pending'
                                )
                                approvals_created += 1
                                print(f"✅ Created Level {level} approval for {approver.email}")
                        else:
                            print(f"⚠️ No users in {group_name} for Level {level}")
                    except Group.DoesNotExist:
                        print(f"⚠️ Group {group_name} does not exist for Level {level}")
            
            # Send email notifications
            if approvals_created == 6:
                # Send email to requester
                send_request_submitted_email(expense_request)
                
                # Send emails to all approvers
                for approval in expense_request.approvals.all():
                    send_approver_notification_email(approval)
            
            if approvals_created == 6:
                messages.success(request, 'Your request has been submitted successfully! All 6 approvers have been notified.')
            else:
                messages.warning(request, f'Your request was submitted but only {approvals_created} of 6 approvers were assigned.')
            
            if request.user.is_authenticated:
                return redirect('core:my_requests')
            else:
                return render(request, 'core/request_confirmation.html', {
                    'request': expense_request
                })
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = RequestForm(user=request.user if request.user.is_authenticated else None)
    
    return render(request, 'core/submit_request.html', {'form': form})

@login_required
def my_requests(request):
    """
    View for users to see their own requests
    """
    requests_list = Request.objects.filter(user=request.user).order_by('-created_at')
    
    # Filter by status if provided
    status = request.GET.get('status')
    if status:
        requests_list = requests_list.filter(status=status)
    
    paginator = Paginator(requests_list, 10)
    page = request.GET.get('page')
    requests = paginator.get_page(page)
    
    return render(request, 'core/my_requests.html', {
        'requests': requests,
        'current_status': status
    })

@login_required
def request_detail(request, request_number):
    """
    View for viewing a specific request
    """
    expense_request = get_object_or_404(Request, request_number=request_number)
    
    # Check if user has permission to view
    if expense_request.user != request.user and not request.user.is_staff:
        messages.error(request, "You don't have permission to view this request.")
        return redirect('core:my_requests')
    
    # Get approvals and comments
    approvals = expense_request.approvals.all().order_by('level')
    comments = expense_request.comments.all().order_by('-created_at')
    
    # Comment form
    if request.method == 'POST' and 'add_comment' in request.POST:
        comment_form = CommentForm(request.POST, request.FILES)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.request = expense_request
            comment.user = request.user
            comment.ip_address = request.META.get('REMOTE_ADDR')
            comment.save()
            messages.success(request, 'Comment added successfully.')
            return redirect('core:request_detail', request_number=request_number)
    else:
        comment_form = CommentForm()
    
    return render(request, 'core/request_detail.html', {
        'request': expense_request,
        'approvals': approvals,
        'comments': comments,
        'comment_form': comment_form
    })

@login_required
def approver_dashboard(request):
    """
    View for approvers to see pending requests
    """
    # DEBUG: Print information to console
    import sys
    print("\n" + "="*50, file=sys.stderr)
    print("APPROVER DASHBOARD ACCESS ATTEMPT", file=sys.stderr)
    print(f"User: {request.user.username}", file=sys.stderr)
    print(f"User ID: {request.user.id}", file=sys.stderr)
    print(f"is_approver property: {request.user.is_approver}", file=sys.stderr)
    print(f"approval_level property: {request.user.approval_level}", file=sys.stderr)
    
    # Get groups directly
    groups = list(request.user.groups.values_list('name', flat=True))
    print(f"Groups from database: {groups}", file=sys.stderr)
    
    # Check if in approver groups using direct query
    from django.contrib.auth.models import Group
    is_approver_direct = Group.objects.filter(
        name__in=['Level 1 Approvers - Initial Review', 
                  'Level 2 Approvers - Secondary Review',
                  'Level 3 Approvers - Team Lead',
                  'Level 4 Approvers - Department Manager',
                  'Level 5 Approvers - Finance Officer',
                  'Level 6 Approvers - Super Approver'],
        user=request.user
    ).exists()
    print(f"Direct group check result: {is_approver_direct}", file=sys.stderr)
    
    # Check if user is in any approver group
    is_level1 = Group.objects.filter(name='Level 1 Approvers - Initial Review', user=request.user).exists()
    is_level2 = Group.objects.filter(name='Level 2 Approvers - Secondary Review', user=request.user).exists()
    is_level3 = Group.objects.filter(name='Level 3 Approvers - Team Lead', user=request.user).exists()
    is_level4 = Group.objects.filter(name='Level 4 Approvers - Department Manager', user=request.user).exists()
    is_level5 = Group.objects.filter(name='Level 5 Approvers - Finance Officer', user=request.user).exists()
    is_level6 = Group.objects.filter(name='Level 6 Approvers - Super Approver', user=request.user).exists()
    
    print(f"Is Level 1 Approver: {is_level1}", file=sys.stderr)
    print(f"Is Level 2 Approver: {is_level2}", file=sys.stderr)
    print(f"Is Level 3 Approver: {is_level3}", file=sys.stderr)
    print(f"Is Level 4 Approver: {is_level4}", file=sys.stderr)
    print(f"Is Level 5 Approver: {is_level5}", file=sys.stderr)
    print(f"Is Level 6 Approver: {is_level6}", file=sys.stderr)
    print("="*50 + "\n", file=sys.stderr)
    
    # Check if user is an approver
    if not request.user.is_approver:
        messages.error(
            request, 
            f"You don't have permission to access the approver dashboard. "
            f"Your groups: {groups}"
        )
        return redirect('dashboard')
    
    # Get pending approvals for this approver
    pending_approvals = Approval.objects.filter(
        approver=request.user,
        status='pending'
    ).select_related('request').order_by('request__priority', 'request__created_at')
    
    # Get recent actions
    recent_actions = Approval.objects.filter(
        approver=request.user
    ).exclude(
        status='pending'
    ).select_related('request').order_by('-action_taken_at')[:20]
    
    return render(request, 'core/approver_dashboard.html', {
        'pending_approvals': pending_approvals,
        'recent_actions': recent_actions
    })

@login_required
def process_approval(request, approval_id):
    """
    View for approvers to approve/reject requests
    """
    approval = get_object_or_404(Approval, id=approval_id, approver=request.user)
    
    if approval.status != 'pending':
        messages.error(request, 'This approval has already been processed.')
        return redirect('core:approver_dashboard')
    
    if request.method == 'POST':
        form = ApprovalForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            comments = form.cleaned_data['comments']
            
            # Update approval
            approval.status = 'approved' if action == 'approve' else 'rejected'
            approval.comments = comments
            approval.action_taken_at = timezone.now()
            approval.save()  # This will trigger the approval model's save method
            
            # Get updated request
            expense_request = approval.request
            
            # Calculate current stats
            total_approvals = expense_request.approvals.filter(status='approved').count()
            total_rejections = expense_request.approvals.filter(status='rejected').count()
            total_pending = expense_request.approvals.filter(status='pending').count()
            
            # Send email notifications based on outcome
            if action == 'approve':
                # Check if threshold met or fully approved
                if expense_request.approval_threshold_met:
                    send_status_update_email(expense_request, 'threshold_met', comments=comments)
                    
                    if expense_request.status == 'approved':
                        send_status_update_email(expense_request, 'approved', comments=comments)
                else:
                    send_status_update_email(expense_request, 'level_approved', level=approval.level, comments=comments)
                
                # Notify next level approvers
                next_level = approval.level + 1
                next_approvals = expense_request.approvals.filter(level=next_level, status='pending')
                for next_approval in next_approvals:
                    send_approver_notification_email(next_approval)
                    
            elif action == 'reject':
                send_status_update_email(expense_request, 'rejected', comments=comments)
            
            # Status messages based on outcome
            if action == 'reject':
                messages.warning(
                    request, 
                    f'Request rejected. ({total_rejections} rejection(s))'
                )
            
            elif action == 'approve':
                if expense_request.approval_threshold_met:
                    messages.success(
                        request, 
                        f'Approval threshold met! ({total_approvals}/{expense_request.minimum_approvals_required} minimum approvals achieved)'
                    )
                    
                    if total_pending == 0:
                        messages.success(request, 'All approvals processed! Request fully approved.')
                else:
                    messages.info(
                        request, 
                        f'Approval recorded. ({total_approvals}/{expense_request.minimum_approvals_required} approvals needed)'
                    )
            
            return redirect('core:approver_dashboard')
    else:
        form = ApprovalForm()
    
    return render(request, 'core/process_approval.html', {
        'approval': approval,
        'form': form
    })

# Optional test view for email debugging
@login_required
def test_email(request):
    """Test view to verify email configuration"""
    if not request.user.is_superuser:
        return HttpResponse("Unauthorized", status=401)
    
    from .models import Request  # Only keep this import
    
    latest_request = Request.objects.last()
    
    if not latest_request:
        return HttpResponse("No requests found")
    
    # Test requester email
    send_request_submitted_email(latest_request)
    
    # Test approver email (first pending approval)
    pending_approval = latest_request.approvals.filter(status='pending').first()
    if pending_approval:
        send_approver_notification_email(pending_approval)
    
    # Test status update
    send_status_update_email(latest_request, 'approved', comments="Test email")
    
    return HttpResponse("""
        <h1>Test Emails Sent</h1>
        <p>Check your email inbox and console for results.</p>
        <ul>
            <li>✅ Request Submitted Email</li>
            <li>✅ Approver Notification Email</li>
            <li>✅ Status Update Email</li>
        </ul>
        <p><a href="/core/approver-dashboard/">Return to Dashboard</a></p>
    """)

# ==================== ERROR HANDLERS ====================

def ratelimit_error(request, exception=None):
    """Rate limit exceeded page (429)"""
    return render(request, 'core/429.html', status=429)

def bad_request(request, exception=None):
    """400 Bad Request error handler"""
    return render(request, 'core/400.html', status=400)

def permission_denied(request, exception=None):
    """403 Permission Denied error handler"""
    return render(request, 'core/403.html', status=403)

def page_not_found(request, exception=None):
    """404 Page Not Found error handler"""
    return render(request, 'core/404.html', status=404)

def server_error(request):
    """500 Server Error handler"""
    return render(request, 'core/500.html', status=500)
@login_required
def view_receipt(request, request_number):
    """View receipt separately"""
    from .models import Request
    
    expense_request = get_object_or_404(Request, request_number=request_number)
    
    # Check permission
    if expense_request.user != request.user and not request.user.is_staff:
        messages.error(request, "You don't have permission to view this receipt.")
        return redirect('core:my_requests')
    
    return render(request, 'core/receipt_view.html', {
        'request': expense_request
    })