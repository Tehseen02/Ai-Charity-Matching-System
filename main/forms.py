# your_app/forms.py
from django import forms
from .models import DonorProfile, CharityProfile

class DonorPreferencesForm(forms.ModelForm):
    class Meta:
        model = DonorProfile
        fields = ['causes', 'donation_type', 'impact_level', 'notes']

class CharityPreferencesForm(forms.ModelForm):
    class Meta:
        model = CharityProfile
        fields = ['mission', 'target_donors', 'urgency', 'notes']
