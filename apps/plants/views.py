from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnerObjectMixin, OwnerRequiredMixin
from apps.plants.forms import MultiplePhotoUploadForm, PlantEventForm, PlantForm
from apps.plants.models import EVENT_ICONS, EventType, Plant, PlantEvent
from apps.plants.services.plant_service import (
    create_quick_event,
    get_plant_timeline,
    upload_photos,
)


class PlantListView(OwnerRequiredMixin, ListView):
    model = Plant
    template_name = 'plants/plant_list.html'
    context_object_name = 'plants'

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related('species', 'current_location')
            .filter(alive=True)
        )


class PlantDetailView(OwnerObjectMixin, DetailView):
    model = Plant
    template_name = 'plants/plant_detail.html'
    context_object_name = 'plant'

    def get_queryset(self):
        return Plant.objects.select_related('species', 'current_location')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        plant = self.object
        ctx['timeline'] = get_plant_timeline(plant)
        ctx['event_icons'] = EVENT_ICONS
        ctx['event_types'] = EventType.choices
        ctx['tasks'] = plant.tasks.filter(completed_at__isnull=True).order_by('due_date')
        ctx['photo_form'] = MultiplePhotoUploadForm()
        ctx['event_form'] = PlantEventForm()
        return ctx


class PlantCreateView(LoginRequiredMixin, CreateView):
    model = Plant
    form_class = PlantForm
    template_name = 'plants/plant_form.html'

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        from apps.garden.models import Location
        form.fields['current_location'].queryset = Location.objects.filter(
            owner=self.request.user
        )
        return form

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('plants:detail', kwargs={'pk': self.object.pk})


class PlantUpdateView(OwnerObjectMixin, UpdateView):
    model = Plant
    form_class = PlantForm
    template_name = 'plants/plant_form.html'

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        from apps.garden.models import Location
        form.fields['current_location'].queryset = Location.objects.filter(
            owner=self.request.user
        )
        return form

    def get_success_url(self):
        return reverse_lazy('plants:detail', kwargs={'pk': self.object.pk})


class PlantDeleteView(OwnerObjectMixin, DeleteView):
    model = Plant
    template_name = 'plants/plant_confirm_delete.html'
    success_url = reverse_lazy('plants:list')

    def form_valid(self, form):
        self.object.soft_delete()
        return redirect(self.success_url)

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.soft_delete()
        return redirect(self.success_url)


class QuickEventView(LoginRequiredMixin, View):
    def post(self, request, pk, event_type):
        plant = get_object_or_404(Plant, pk=pk, owner=request.user)
        if event_type not in EventType.values:
            return HttpResponse(status=400)
        notes = request.POST.get('notes', '')
        create_quick_event(plant, event_type, notes)
        return redirect('plants:detail', pk=pk)


class PlantEventCreateView(OwnerObjectMixin, CreateView):
    model = PlantEvent
    form_class = PlantEventForm
    template_name = 'plants/event_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.plant = get_object_or_404(
            Plant, pk=kwargs['plant_pk'], owner=request.user
        )
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.plant = self.plant
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('plants:detail', kwargs={'pk': self.plant.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['plant'] = self.plant
        return ctx


class PlantPhotoUploadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        plant = get_object_or_404(Plant, pk=pk, owner=request.user)
        form = MultiplePhotoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            images = request.FILES.getlist('images')
            upload_photos(plant, images, form.cleaned_data.get('caption', ''))
        return redirect('plants:detail', pk=pk)
