from django import forms
from django.forms.widgets import FileInput

from apps.plants.models import Plant, PlantEvent, PlantPhoto, PlantSpecies


class MultipleFileInput(FileInput):
    allow_multiple_selected = True


class PlantForm(forms.ModelForm):
    class Meta:
        model = Plant
        fields = [
            'species', 'custom_name', 'purchase_date', 'purchase_price',
            'purchase_place', 'notes', 'current_location', 'alive',
        ]
        widgets = {
            'purchase_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'custom_name': forms.TextInput(attrs={'class': 'form-control'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'purchase_place': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'species': forms.Select(attrs={'class': 'form-select'}),
            'current_location': forms.Select(attrs={'class': 'form-select'}),
        }


class PlantEventForm(forms.ModelForm):
    class Meta:
        model = PlantEvent
        fields = ['event_type', 'datetime', 'notes']
        widgets = {
            'event_type': forms.Select(attrs={'class': 'form-select'}),
            'datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
                format='%Y-%m-%dT%H:%M',
            ),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class PlantPhotoForm(forms.ModelForm):
    class Meta:
        model = PlantPhoto
        fields = ['image', 'datetime', 'caption']
        widgets = {
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'},
            ),
            'caption': forms.TextInput(attrs={'class': 'form-control'}),
        }


class MultiplePhotoUploadForm(forms.Form):
    images = forms.FileField(
        widget=MultipleFileInput(attrs={'class': 'form-control'}),
        label='Fotografie',
    )
    caption = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Popisek',
    )
