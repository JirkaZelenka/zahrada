import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnerObjectMixin, OwnerRequiredMixin
from apps.garden.forms import GardenLayoutForm, LocationForm
from apps.garden.models import Location
from apps.garden.services.layout_service import (
    get_layout_data,
    get_or_create_default_layout,
    get_plants_for_editor,
    get_species_catalog_for_editor,
    save_layout,
)
from apps.plants.models import Plant


class LocationListView(OwnerRequiredMixin, ListView):
    model = Location
    template_name = 'garden/location_list.html'
    context_object_name = 'locations'

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .prefetch_related('layouts__garden_objects')
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        for location in ctx['locations']:
            layout = next(iter(location.layouts.all()), None)
            if not layout:
                location.layout_preview = None
                continue
            occupied = set()
            for obj in layout.garden_objects.all():
                gw = getattr(obj, 'grid_width', 1) or 1
                gh = getattr(obj, 'grid_height', 1) or 1
                for dy in range(gh):
                    for dx in range(gw):
                        occupied.add((obj.x + dx, obj.y + dy))
            location.layout_preview = {
                'width': layout.width,
                'height': layout.height,
                'rows': [
                    [
                        {'filled': (x, y) in occupied}
                        for x in range(layout.width)
                    ]
                    for y in range(layout.height)
                ],
            }
        return ctx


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
        # Pass a Python dict — json_script serializes it once (do not json.dumps here).
        ctx['layout_data_json'] = {
            **layout_data,
            'location_id': str(self.object.pk),
            'plants': get_plants_for_editor(self.request.user, self.object),
            'species_catalog': get_species_catalog_for_editor(),
        }
        ctx['layout_form'] = GardenLayoutForm(instance=layout)
        return ctx


class LayoutSaveView(OwnerObjectMixin, View):
    model = Location

    def post(self, request, pk):
        location = get_object_or_404(Location, pk=pk, owner=request.user)
        layout = get_or_create_default_layout(location)

        if request.content_type and 'application/json' in request.content_type:
            try:
                data = json.loads(request.body)
                objects_data = data.get('objects', [])
                validated = []
                for obj in objects_data:
                    plant = get_object_or_404(
                        Plant, pk=obj['plant_id'], owner=request.user
                    )
                    default_w, default_h = plant.effective_grid_size()
                    grid_w = max(1, min(5, int(obj.get('grid_width', default_w))))
                    grid_h = max(1, min(5, int(obj.get('grid_height', default_h))))
                    validated.append({
                        'plant_id': str(plant.id),
                        'x': int(obj['x']),
                        'y': int(obj['y']),
                        'rotation': int(obj.get('rotation', 0)),
                        'grid_width': grid_w,
                        'grid_height': grid_h,
                    })

                width = int(data['width']) if data.get('width') is not None else layout.width
                height = int(data['height']) if data.get('height') is not None else layout.height
                validated = [
                    obj for obj in validated
                    if (
                        0 <= obj['x'] < width
                        and 0 <= obj['y'] < height
                        and obj['x'] + obj['grid_width'] <= width
                        and obj['y'] + obj['grid_height'] <= height
                    )
                ]

                location_plant_ids = data.get('location_plant_ids')
                if location_plant_ids is not None:
                    location_plant_ids = [
                        str(get_object_or_404(Plant, pk=pid, owner=request.user).id)
                        for pid in location_plant_ids
                    ]
                    for obj in validated:
                        if obj['plant_id'] not in location_plant_ids:
                            location_plant_ids.append(obj['plant_id'])

                save_layout(
                    layout,
                    width=width,
                    height=height,
                    objects_data=validated,
                    location_plant_ids=location_plant_ids,
                )
                return JsonResponse({'status': 'ok'})
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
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
