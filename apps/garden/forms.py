from django import forms

from apps.garden.models import GardenLayout, Location


class LocationForm(forms.ModelForm):
    class Meta:
        model = Location
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class GardenLayoutForm(forms.ModelForm):
    class Meta:
        model = GardenLayout
        fields = ['name', 'width', 'height']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'width': forms.NumberInput(attrs={'class': 'form-control', 'min': 5, 'max': 50}),
            'height': forms.NumberInput(attrs={'class': 'form-control', 'min': 5, 'max': 50}),
        }
