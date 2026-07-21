from django import forms
from django.forms.widgets import FileInput

from apps.plants.models import Plant, PlantEvent, PlantPhoto, PlantSpecies, Tag


class MultipleFileInput(FileInput):
    allow_multiple_selected = True


class PlantForm(forms.ModelForm):
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Štítky',
    )

    class Meta:
        model = Plant
        fields = [
            'species', 'custom_name', 'variety', 'purchase_date', 'purchase_price',
            'purchase_place', 'notes', 'current_location', 'tags', 'alive',
            'grid_width', 'grid_height',
        ]
        widgets = {
            'purchase_date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date', 'class': 'form-control'},
            ),
            'custom_name': forms.TextInput(attrs={'class': 'form-control'}),
            'variety': forms.TextInput(attrs={'class': 'form-control'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'purchase_place': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'species': forms.Select(attrs={'class': 'form-select'}),
            'current_location': forms.Select(attrs={'class': 'form-select'}),
            'alive': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'grid_width': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'grid_height': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        Tag.ensure_defaults()
        self.fields['purchase_date'].input_formats = ['%Y-%m-%d']
        self.fields['tags'].queryset = Tag.objects.all()
        self.fields['tags'].widget.attrs['class'] = 'tag-checkboxes'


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


class PlantSpeciesForm(forms.ModelForm):
    generated_photo = forms.CharField(required=False, widget=forms.HiddenInput)
    generated_icon = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = PlantSpecies
        fields = [
            'common_name', 'latin_name', 'description', 'category', 'sunlight',
            'watering_description', 'fertilizing_description', 'soil', 'temperature',
            'difficulty', 'environment', 'average_price',
            'expected_width_cm', 'expected_height_cm', 'grid_width', 'grid_height',
            'icon_style', 'icon_color',
            'default_image', 'icon',
        ]
        widgets = {
            'common_name': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_common_name'}),
            'latin_name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'category': forms.TextInput(attrs={'class': 'form-control'}),
            'sunlight': forms.Select(attrs={'class': 'form-select'}),
            'watering_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'fertilizing_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'soil': forms.TextInput(attrs={'class': 'form-control'}),
            'temperature': forms.TextInput(attrs={'class': 'form-control'}),
            'difficulty': forms.Select(attrs={'class': 'form-select'}),
            'environment': forms.Select(attrs={'class': 'form-select'}),
            'average_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'expected_width_cm': forms.NumberInput(attrs={'class': 'form-control'}),
            'expected_height_cm': forms.NumberInput(attrs={'class': 'form-control'}),
            'grid_width': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'grid_height': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'icon_style': forms.HiddenInput(),
            'icon_color': forms.HiddenInput(),
            'default_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'icon': forms.ClearableFileInput(attrs={'class': 'form-control'}),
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
