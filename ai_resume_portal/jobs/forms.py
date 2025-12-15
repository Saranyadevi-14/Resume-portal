# forms.py
from django import forms

class JobApplyForm(forms.Form):
    why_apply = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        label="Why are you suitable for this role?"
    )
    experience_years = forms.IntegerField(label="Years of Experience")
    notice_period = forms.CharField(label="Notice Period")
