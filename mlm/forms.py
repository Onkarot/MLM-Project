from django import forms
from .models import User, TIER_CHOICES
from django.core.exceptions import ValidationError

class UserRegistrationForm(forms.ModelForm):
    referral_code = forms.CharField(max_length=10, required=False)
    password = forms.CharField(widget=forms.PasswordInput)
    
    class Meta:
        model = User
        fields = ['full_name', 'email', 'phone_number', 'password', 'tier_amount', 'referral_code']
        
    def clean_referral_code(self):
        code = self.cleaned_data.get('referral_code')
        if not code:
            return None
            
        try:
            referrer_user = User.objects.get(referral_code=code)
            return referrer_user
        except User.DoesNotExist:
            raise ValidationError("Invalid Referral Code.")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        
        referrer = self.cleaned_data.get('referral_code')
        if referrer:
            user.referrer = referrer
            
        if commit:
            user.save()
        return user 