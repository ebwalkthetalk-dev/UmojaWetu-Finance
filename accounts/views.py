import logging
from django.contrib.auth import login, logout
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from .forms import CustomUserCreationForm

logger = logging.getLogger(__name__)

def register(request):
    """User registration view"""
    try:
        if request.method == 'POST':
            form = CustomUserCreationForm(request.POST)
            if form.is_valid():
                user = form.save()
                login(request, user)
                messages.success(request, 'Registration successful! Welcome to UmojaWetu Finance.')
                return redirect('dashboard')
            else:
                messages.error(request, 'Please correct the errors below.')
        else:
            form = CustomUserCreationForm()
        
        return render(request, 'registration/register.html', {'form': form})
    except Exception as e:
        print(f"ERROR in register: {str(e)}")
        import traceback
        traceback.print_exc()
        return HttpResponse(f"Registration Error: {str(e)}", status=500)

@login_required
def dashboard(request):
    """User dashboard view"""
    try:
        return render(request, 'dashboard.html', {'user': request.user})
    except Exception as e:
        print(f"ERROR in dashboard: {str(e)}")
        import traceback
        traceback.print_exc()
        return HttpResponse(f"Dashboard Error: {str(e)}", status=500)

def custom_logout(request):
    """Custom logout view with error handling"""
    try:
        print("="*50)
        print("LOGOUT VIEW CALLED")
        print(f"User before logout: {request.user}")
        
        # Perform logout
        logout(request)
        
        print("Logout successful")
        print("="*50)
        
        return redirect('public:home')
    except Exception as e:
        print(f"ERROR in logout: {str(e)}")
        import traceback
        traceback.print_exc()
        return HttpResponse(f"Logout Error: {str(e)}", status=500)