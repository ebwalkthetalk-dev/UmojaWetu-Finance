from django import forms
from .models import Request, RequestComment
import os

class RequestForm(forms.ModelForm):
    """
    Form for submitting expense/refund requests
    """
    # Add field for requesting on behalf of someone else
    ON_BEHALF_CHOICES = (
        ('self', 'Myself'),
        ('member', 'On Behalf of a Member'),
        ('other', 'On Behalf of Someone Else'),
    )
    
    on_behalf_of = forms.ChoiceField(
        choices=ON_BEHALF_CHOICES,
        initial='self',
        widget=forms.RadioSelect,
        required=True,
        label="Who is this request for?"
    )
    
    member_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Enter member number (e.g., UW2024001234)'
        }),
        label="Member Number (if on behalf of a member)"
    )
    
    class Meta:
        model = Request
        fields = [
            'request_type', 'title', 'description', 'category', 'amount',
            'needed_by', 'event_date', 'priority', 'requester_name',
            'requester_email', 'requester_phone', 'receipt',
            'supporting_documents', 'budget_code', 'project_code'
        ]
        widgets = {
            'needed_by': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'event_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter a clear title for your request'}),
            'category': forms.Select(attrs={'class': 'form-control'}),  # This makes it a dropdown
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
            'requester_name': forms.TextInput(attrs={'class': 'form-control'}),
            'requester_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'requester_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+44 77XX XXX XXX'}),
            'budget_code': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'e.g., Dept: Finance, Program: Education'
            }),
            'project_code': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'e.g., INV-2024-001, Event-123'
            }),
            'request_type': forms.Select(attrs={'class': 'form-control'}),
            'priority': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'budget_code': 'Department Reference (Optional)',
            'project_code': 'Expense Reference (Optional)',
            'receipt': 'Upload Receipt',
            'supporting_documents': 'Additional Documents',
            'needed_by': 'Required By Date',
            'event_date': 'Event Date (if applicable)',
        }
        help_texts = {
            'budget_code': 'Specify department, cost center, or program code',
            'project_code': 'Add invoice number, project ID, or any reference',
            'category': 'Select the most appropriate category for this expense',
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # If user is authenticated, pre-fill and make fields read-only
        if self.user and self.user.is_authenticated:
            self.fields['requester_name'].initial = self.user.get_full_name() or self.user.username
            self.fields['requester_email'].initial = self.user.email
            self.fields['requester_phone'].initial = self.user.phone_number
            self.fields['requester_name'].widget.attrs['readonly'] = True
            self.fields['requester_email'].widget.attrs['readonly'] = True
        
        # Add Bootstrap classes to all fields
        for field in self.fields:
            if not isinstance(self.fields[field].widget, (forms.CheckboxInput, forms.RadioSelect)):
                if not self.fields[field].widget.attrs.get('class'):
                    self.fields[field].widget.attrs['class'] = 'form-control'
    
    def clean(self):
        cleaned_data = super().clean()
        on_behalf_of = cleaned_data.get('on_behalf_of')
        member_number = cleaned_data.get('member_number')
        
        # Validate member number if requesting on behalf of a member
        if on_behalf_of == 'member' and not member_number:
            self.add_error('member_number', 'Member number is required when requesting on behalf of a member')
        
        # Validate that amount is positive
        amount = cleaned_data.get('amount')
        if amount and amount <= 0:
            self.add_error('amount', 'Amount must be greater than zero')
        
        return cleaned_data
    
    def clean_receipt(self):
        receipt = self.cleaned_data.get('receipt')
        if receipt:
            # Validate file size (max 5MB)
            if receipt.size > 5 * 1024 * 1024:
                raise forms.ValidationError("File size must be less than 5MB")
            
            # Validate file extension
            ext = os.path.splitext(receipt.name)[1].lower()
            valid_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif']
            if ext not in valid_extensions:
                raise forms.ValidationError("Only PDF, JPG, JPEG, PNG, and GIF files are allowed")
        
        return receipt
    
    def clean_supporting_documents(self):
        documents = self.cleaned_data.get('supporting_documents')
        if documents:
            # Validate file size (max 10MB for additional documents)
            if documents.size > 10 * 1024 * 1024:
                raise forms.ValidationError("File size must be less than 10MB")
            
            # Validate file extension
            ext = os.path.splitext(documents.name)[1].lower()
            valid_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.doc', '.docx', '.xls', '.xlsx']
            if ext not in valid_extensions:
                raise forms.ValidationError("Only PDF, images, and Office documents are allowed")
        
        return documents


class ApprovalForm(forms.Form):
    """
    Form for approvers to approve/reject requests
    """
    ACTION_CHOICES = (
        ('approve', 'Approve'),
        ('reject', 'Reject'),
    )
    
    action = forms.ChoiceField(
        choices=ACTION_CHOICES, 
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Decision"
    )
    comments = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 3, 
            'class': 'form-control', 
            'placeholder': 'Please provide comments, especially if rejecting...'
        }), 
        required=False,
        label="Comments"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['comments'].label = "Comments (required for rejection)"
    
    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get('action')
        comments = cleaned_data.get('comments')
        
        # Require comments for rejection
        if action == 'reject' and not comments:
            self.add_error('comments', 'Comments are required when rejecting a request')
        
        return cleaned_data


class CommentForm(forms.ModelForm):
    """
    Form for adding comments to requests
    """
    class Meta:
        model = RequestComment
        fields = ['comment', 'is_internal', 'attachment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 3, 
                'class': 'form-control', 
                'placeholder': 'Add your comment...'
            }),
            'is_internal': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'attachment': forms.FileInput(attrs={
                'class': 'form-control'
            }),
        }
        labels = {
            'comment': 'Comment',
            'is_internal': 'Internal Note (visible only to staff)',
            'attachment': 'Attachment (optional)',
        }
    
    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')
        if attachment:
            # Validate file size (max 5MB)
            if attachment.size > 5 * 1024 * 1024:
                raise forms.ValidationError("File size must be less than 5MB")
            
            # Validate file extension
            ext = os.path.splitext(attachment.name)[1].lower()
            valid_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.doc', '.docx']
            if ext not in valid_extensions:
                raise forms.ValidationError("Only PDF, images, and Word documents are allowed")
        
        return attachment