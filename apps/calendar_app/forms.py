from django import forms

from apps.calendar_app.models import CalendarTask


class CalendarTaskForm(forms.ModelForm):
    class Meta:
        model = CalendarTask
        fields = ['plant', 'title', 'description', 'due_date', 'repeat']
        widgets = {
            'plant': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'due_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'repeat': forms.Select(attrs={'class': 'form-select'}),
        }
