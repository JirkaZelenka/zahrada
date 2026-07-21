from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnerObjectMixin, OwnerRequiredMixin
from apps.plants.forms import MultiplePhotoUploadForm, PlantEventForm, PlantForm, PlantSpeciesForm
from apps.plants.models import EVENT_ICONS, EventType, Plant, PlantEvent, PlantSpecies, Tag
from apps.plants.services.plant_service import (
    create_quick_event,
    get_plant_timeline,
    suggest_tags_for_plant,
    upload_photos,
)


SORT_OPTIONS = {
    'name': ('custom_name', 'Název A–Z'),
    'name_desc': ('-custom_name', 'Název Z–A'),
    'date': ('-purchase_date', 'Datum nákupu (nejnovější)'),
    'date_asc': ('purchase_date', 'Datum nákupu (nejstarší)'),
    'price': ('-purchase_price', 'Cena (nejvyšší)'),
    'price_asc': ('purchase_price', 'Cena (nejnižší)'),
    'location': ('current_location__name', 'Lokace A–Z'),
}


class PlantListView(OwnerRequiredMixin, ListView):
    model = Plant
    template_name = 'plants/plant_list.html'
    context_object_name = 'plants'

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .select_related('species', 'current_location')
            .prefetch_related('tags')
            .filter(alive=True)
        )
        tag_slug = self.request.GET.get('tag')
        if tag_slug:
            qs = qs.filter(tags__slug=tag_slug)

        location_id = self.request.GET.get('location')
        if location_id:
            qs = qs.filter(current_location_id=location_id)

        sort = self.request.GET.get('sort', 'name')
        order = SORT_OPTIONS.get(sort, SORT_OPTIONS['name'])[0]
        if sort.startswith('location'):
            qs = qs.order_by(F('current_location__name').asc(nulls_last=True), 'custom_name')
        elif 'purchase' in order or order.lstrip('-') in ('purchase_date', 'purchase_price'):
            field = order.lstrip('-')
            descending = order.startswith('-')
            expr = F(field)
            qs = qs.order_by(
                expr.desc(nulls_last=True) if descending else expr.asc(nulls_last=True),
                'custom_name',
            )
        else:
            qs = qs.order_by(order)
        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        Tag.ensure_defaults()
        from apps.garden.models import Location

        ctx['all_tags'] = Tag.objects.all()
        ctx['locations'] = Location.objects.filter(owner=self.request.user)
        ctx['sort_options'] = SORT_OPTIONS
        ctx['current_sort'] = self.request.GET.get('sort', 'name')
        ctx['current_tag'] = self.request.GET.get('tag', '')
        ctx['current_location'] = self.request.GET.get('location', '')

        species_qs = PlantSpecies.objects.order_by('category', 'common_name')
        category_filter = self.request.GET.get('species_cat', '')
        species_q = self.request.GET.get('species_q', '').strip()
        if category_filter:
            species_qs = species_qs.filter(category=category_filter)
        if species_q:
            from django.db.models import Q
            species_qs = species_qs.filter(
                Q(common_name__icontains=species_q)
                | Q(latin_name__icontains=species_q)
            )
        ctx['species_catalog'] = species_qs
        ctx['species_categories'] = (
            PlantSpecies.objects.exclude(category='')
            .values_list('category', flat=True)
            .distinct()
            .order_by('category')
        )
        ctx['species_cat'] = category_filter
        ctx['species_q'] = species_q
        return ctx


class PlantDetailView(OwnerObjectMixin, DetailView):
    model = Plant
    template_name = 'plants/plant_detail.html'
    context_object_name = 'plant'

    def get_queryset(self):
        return Plant.objects.select_related('species', 'current_location').prefetch_related('tags')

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

    def get_initial(self):
        initial = super().get_initial()
        Tag.ensure_defaults()
        species_id = self.request.GET.get('species')
        if species_id:
            if PlantSpecies.objects.filter(pk=species_id).exists():
                initial['species'] = species_id
                sp = PlantSpecies.objects.filter(pk=species_id).first()
                if sp and not initial.get('custom_name'):
                    initial['custom_name'] = sp.common_name
        return initial

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        if not form.cleaned_data.get('tags'):
            suggested = suggest_tags_for_plant(self.object)
            if suggested:
                self.object.tags.set(suggested)
        return response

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


def _apply_species_images(form, species):
    """Přiřadí nahrané / vygenerované obrázky k druhu (před species.save())."""
    import base64

    from django.core.files.base import ContentFile
    from django.utils.text import slugify

    slug = slugify(species.common_name, allow_unicode=False) or 'druh'
    photo_b64 = (form.cleaned_data.get('generated_photo') or '').strip()
    icon_b64 = (form.cleaned_data.get('generated_icon') or '').strip()

    # Nový upload ze request.FILES má prioritu před vygenerovaným náhledem.
    # (cleaned_data u update obsahuje i stávající soubor — ten nesmí blokovat generování.)
    if photo_b64 and 'default_image' not in form.files:
        if species.default_image:
            species.default_image.delete(save=False)
        species.default_image.save(
            f'{slug}.png', ContentFile(base64.b64decode(photo_b64)), save=False
        )
    if icon_b64 and 'icon' not in form.files:
        if species.icon:
            species.icon.delete(save=False)
        species.icon.save(
            f'{slug}.png', ContentFile(base64.b64decode(icon_b64)), save=False
        )
    return species


class SpeciesFormMixin:
    template_name = 'plants/species_form.html'
    success_url = reverse_lazy('plants:list')

    def get_context_data(self, **kwargs):
        from apps.plants.services.species_assets import available_icon_styles

        ctx = super().get_context_data(**kwargs)
        ctx['icon_styles'] = available_icon_styles()
        return ctx


class PlantSpeciesCreateView(SpeciesFormMixin, LoginRequiredMixin, CreateView):
    model = PlantSpecies
    form_class = PlantSpeciesForm

    def form_valid(self, form):
        from django.contrib import messages

        species = form.save(commit=False)
        _apply_species_images(form, species)
        species.save()
        self.object = species
        messages.success(
            self.request,
            f'Druh „{self.object.common_name}“ byl přidán. Můžete ho vybrat u rostliny.',
        )
        return redirect(self.get_success_url())


class PlantSpeciesUpdateView(SpeciesFormMixin, LoginRequiredMixin, UpdateView):
    model = PlantSpecies
    form_class = PlantSpeciesForm
    context_object_name = 'species'

    def form_valid(self, form):
        from django.contrib import messages

        species = form.save(commit=False)
        _apply_species_images(form, species)
        species.save()
        self.object = species
        messages.success(
            self.request,
            f'Druh „{self.object.common_name}“ byl uložen.',
        )
        return redirect(self.get_success_url())


class SpeciesGenerateImagesView(LoginRequiredMixin, View):
    """AJAX: vygeneruj profilovou fotku + ikonu podle názvu (lze opakovat)."""

    def post(self, request):
        import base64
        import json

        from apps.plants.services.species_assets import suggest_visuals

        try:
            payload = json.loads(request.body.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = request.POST

        name = (payload.get('name') or '').strip()
        if not name:
            return JsonResponse({'error': 'Zadejte název rostliny.'}, status=400)

        try:
            variant = int(payload.get('variant') or 0)
        except (TypeError, ValueError):
            variant = 0
        variant = max(0, min(variant, 999))

        style = (payload.get('style') or '').strip() or None
        color = (payload.get('color') or '').strip() or None
        mode = (payload.get('mode') or 'both').strip().lower()
        if mode not in ('both', 'style', 'color'):
            mode = 'both'

        result = suggest_visuals(
            name, variant=variant, style=style, color=color, mode=mode
        )
        return JsonResponse({
            'style': result['style'],
            'color': result['color'],
            'mode': result['mode'],
            'variant': variant,
            'photo': base64.b64encode(result['photo_png']).decode('ascii'),
            'icon': base64.b64encode(result['icon_png']).decode('ascii'),
        })
