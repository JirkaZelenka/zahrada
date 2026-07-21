import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnerObjectMixin, OwnerRequiredMixin
from apps.garden.forms import GardenLayoutForm, LocationForm
from apps.garden.models import GardenLayout, Location
from apps.garden.services.layout_service import (
    get_layout_data,
    get_or_create_default_layout,
    save_layout_objects,
)
from apps.plants.models import Plant


class LocationListView(OwnerRequiredMixin, ListView):
    model = Location
    template_name = 'garden/location_list.html'
    context_object_name = 'locations'


class LocationCreateView(LoginRequiredMixin, CreateView):
    model = Location
    form_class = LocationForm
    template_name = 'garden/location_form.html'
    success_url = reverse_lazy('garden:location_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        get_or_create_default_layout(self.object)
        return response


class LocationUpdateView(OwnerObjectMixin, UpdateView):
    model = Location
    form_class = LocationForm
    template_name = 'garden/location_form.html'
    success_url = reverse_lazy('garden:location_list')


class LocationDeleteView(OwnerObjectMixin, DeleteView):
    model = Location
    template_name = 'garden/location_confirm_delete.html'
    success_url = reverse_lazy('garden:location_list')

    def form_valid(self, form):
        self.object.soft_delete()
        return redirect(self.success_url)


class LayoutEditorView(OwnerObjectMixin, DetailView):
    model = Location
    template_name = 'garden/layout_editor.html'
    context_object_name = 'location'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        layout = get_or_create_default_layout(self.object)
        layout_data = get_layout_data(layout)
        ctx['layout'] = layout
        ctx['layout_data'] = layout_data
        ctx['layout_data_json'] = json.dumps(layout_data)
        ctx['layout_form'] = GardenLayoutForm(instance=layout)
        ctx['available_plants'] = Plant.objects.filter(
            owner=self.request.user, alive=True
        ).select_related('species')
        return ctx


class LayoutSaveView(OwnerObjectMixin, View):
    model = Location

    def post(self, request, pk):
        location = get_object_or_404(Location, pk=pk, owner=request.user)
        layout = get_or_create_default_layout(location)

        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
                objects_data = data.get('objects', [])
                validated = []
                for obj in objects_data:
                    plant = get_object_or_404(
                        Plant, pk=obj['plant_id'], owner=request.user
                    )
                    validated.append({
                        'plant_id': str(plant.id),
                        'x': obj['x'],
                        'y': obj['y'],
                        'rotation': obj.get('rotation', 0),
                    })
                save_layout_objects(layout, validated)
                return JsonResponse({'status': 'ok'})
            except (json.JSONDecodeError, KeyError):
                return JsonResponse({'status': 'error'}, status=400)

        layout_form = GardenLayoutForm(request.POST, instance=layout)
        if layout_form.is_valid():
            layout_form.save()
            return JsonResponse({'status': 'ok'})
        return JsonResponse({'status': 'error', 'errors': layout_form.errors}, status=400)


class LayoutDataView(OwnerObjectMixin, View):
    model = Location

    def get(self, request, pk):
        location = get_object_or_404(Location, pk=pk, owner=request.user)
        layout = get_or_create_default_layout(location)
        return JsonResponse(get_layout_data(layout))
