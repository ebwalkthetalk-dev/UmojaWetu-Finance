from django import forms
from .models import Service

class DonationForm(forms.Form):
    """
    Form for accepting donations with custom amount
    """
    AMOUNT_CHOICES = (
        ('10', '£10'),
        ('25', '£25'),
        ('50', '£50'),
        ('100', '£100'),
        ('custom', 'Custom Amount'),
    )
    
    amount_choice = forms.ChoiceField(
        choices=AMOUNT_CHOICES,
        widget=forms.RadioSelect,
        initial='25',
        label="Select Amount"
    )
    
    custom_amount = forms.DecimalField(
        max_digits=10, 
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter amount in £',
            'min': '1',
            'step': '0.01'
        }),
        label="Custom Amount"
    )
    
    # Payer information
    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'})
    )
    last_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'})
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+44 77XX XXXXXX'})
    )
    
    # Payment Reference - WITH NON MEMBER OPTION
    reference_type = forms.ChoiceField(
        choices=[
            ('sponsor', 'Sponsor (AGS26)'),
            ('wawakilishi', 'Organiser (AGW26)'),
            ('member', 'Member (AGM26)'),
            ('volunteer', 'Volunteer & Others (AGO26)'),
            ('general', 'Non Member'),  # ADDED!
        ],
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'reference-type-select'
        }),
        required=True,
        label="Reference Type"
    )
    
    # Member fields
    member_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control member-field',
            'placeholder': 'Enter member full name'
        }),
        label="Member Name"
    )
    
    member_registration = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control member-field',
            'placeholder': 'Enter registration number (e.g., AGM26-12345)'
        }),
        label="Registration Number"
    )
    
    # Anonymous option
    is_anonymous = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="Make this donation anonymous"
    )
    
    # Newsletter opt-in
    newsletter_opt_in = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="Keep me updated about Umoja Wetu events and news"
    )
    
    def clean(self):
        cleaned_data = super().clean()
        amount_choice = cleaned_data.get('amount_choice')
        custom_amount = cleaned_data.get('custom_amount')
        reference_type = cleaned_data.get('reference_type')
        member_name = cleaned_data.get('member_name')
        member_registration = cleaned_data.get('member_registration')
        
        # Validate amount
        if amount_choice == 'custom':
            if not custom_amount:
                self.add_error('custom_amount', 'Please enter an amount')
            elif custom_amount < 1:
                self.add_error('custom_amount', 'Amount must be at least £1')
        
        # Validate member fields if reference type is 'member'
        if reference_type == 'member':
            if not member_name:
                self.add_error('member_name', 'Member name is required')
            if not member_registration:
                self.add_error('member_registration', 'Registration number is required')
        
        return cleaned_data
    
    def get_amount(self):
        """Returns the actual amount based on selection"""
        amount_choice = self.cleaned_data.get('amount_choice')
        custom_amount = self.cleaned_data.get('custom_amount')
        
        if amount_choice == 'custom':
            return custom_amount
        else:
            return float(amount_choice)


class ServicePaymentForm(forms.Form):
    """
    Form for paying for specific services (membership, tickets, etc.)
    """
    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '1'})
    )
    
    # Payer information
    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'})
    )
    last_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'})
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+44 77XX XXXXXX'})
    )
    
    # Payment Reference - WITH NON MEMBER OPTION
    reference_type = forms.ChoiceField(
        choices=[
            ('sponsor', 'Sponsor (AGS26)'),
            ('wawakilishi', 'Organiser (AGW26)'),
            ('member', 'Member (AGM26)'),
            ('volunteer', 'Volunteer & Others (AGO26)'),
            ('general', 'Non Member'),  # ADDED!
        ],
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'reference-type-select'
        }),
        required=True,
        label="Reference Type"
    )
    
    # Member fields
    member_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control member-field',
            'placeholder': 'Enter member full name'
        }),
        label="Member Name"
    )
    
    member_registration = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control member-field',
            'placeholder': 'Enter registration number (e.g., AGM26-12345)'
        }),
        label="Registration Number"
    )
    
    def __init__(self, service, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.service = service
        if service.max_quantity > 1:
            self.fields['quantity'].widget.attrs['max'] = service.max_quantity
    
    def clean(self):
        cleaned_data = super().clean()
        reference_type = cleaned_data.get('reference_type')
        member_name = cleaned_data.get('member_name')
        member_registration = cleaned_data.get('member_registration')
        
        # Validate member fields if reference type is 'member'
        if reference_type == 'member':
            if not member_name:
                self.add_error('member_name', 'Member name is required')
            if not member_registration:
                self.add_error('member_registration', 'Registration number is required')
        
        return cleaned_data
    
    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')
        if quantity > self.service.max_quantity:
            raise forms.ValidationError(f"Maximum quantity is {self.service.max_quantity}")
        return quantity