from apps.garden.models import GardenLayout, GardenObject, Location
from apps.plants.models import Plant


def get_or_create_default_layout(location: Location) -> GardenLayout:
    layout = location.layouts.first()
    if layout:
        return layout
    return GardenLayout.objects.create(
        location=location,
        name=f'{location.name} – plán',
        width=20,
        height=10,
    )


def _plant_icon_url(plant: Plant) -> str | None:
    species = plant.species
    if species and species.icon:
        return species.icon.url
    if species and species.default_image:
        return species.default_image.url
    return None


def save_layout_objects(layout: GardenLayout, objects_data: list) -> list:
    plant_ids = [obj['plant_id'] for obj in objects_data]
    # Rostlina smí být jen na jedné mřížce — odeber ji z ostatních layoutů.
    if plant_ids:
        GardenObject.objects.filter(plant_id__in=plant_ids).exclude(layout=layout).delete()
    layout.garden_objects.all().delete()
    created = []
    for obj in objects_data:
        plant = Plant.objects.select_related('species').get(pk=obj['plant_id'])
        default_w, default_h = plant.effective_grid_size()
        grid_w = max(1, min(5, int(obj.get('grid_width', default_w))))
        grid_h = max(1, min(5, int(obj.get('grid_height', default_h))))
        # Velikost z editoru uložíme i do profilu rostliny.
        plant.set_grid_size(grid_w, grid_h, save=True)
        garden_obj = GardenObject.objects.create(
            layout=layout,
            plant_id=obj['plant_id'],
            x=obj['x'],
            y=obj['y'],
            rotation=obj.get('rotation', 0),
            grid_width=grid_w,
            grid_height=grid_h,
        )
        created.append(garden_obj)
    return created


def save_layout(
    layout: GardenLayout,
    *,
    name: str | None = None,
    width: int | None = None,
    height: int | None = None,
    objects_data: list | None = None,
    location_plant_ids: list | None = None,
) -> dict:
    if name is not None:
        layout.name = name
    if width is not None:
        layout.width = width
    if height is not None:
        layout.height = height
    layout.save()

    if objects_data is not None:
        save_layout_objects(layout, objects_data)

    if location_plant_ids is not None:
        location = layout.location
        plant_ids = set(location_plant_ids)
        Plant.objects.filter(owner=location.owner, current_location=location).exclude(
            id__in=plant_ids
        ).update(current_location=None)
        Plant.objects.filter(owner=location.owner, id__in=plant_ids).update(
            current_location=location
        )

    return get_layout_data(layout)


def get_layout_data(layout: GardenLayout) -> dict:
    objects = layout.garden_objects.select_related('plant', 'plant__species').all()
    return {
        'layout': {
            'id': str(layout.id),
            'name': layout.name,
            'width': layout.width,
            'height': layout.height,
        },
        'objects': [
            {
                'id': str(obj.id),
                'plant_id': str(obj.plant_id),
                'plant_name': obj.plant.custom_name,
                'icon_url': _plant_icon_url(obj.plant),
                'x': obj.x,
                'y': obj.y,
                'rotation': obj.rotation,
                'grid_width': obj.grid_width,
                'grid_height': obj.grid_height,
            }
            for obj in objects
        ],
    }


def get_plants_for_editor(user, location: Location) -> list[dict]:
    plants = (
        Plant.objects.filter(owner=user, alive=True)
        .select_related('species', 'current_location')
        .order_by('custom_name')
    )
    result = []
    for plant in plants:
        gw, gh = plant.effective_grid_size()
        result.append({
            'id': str(plant.pk),
            'name': plant.custom_name,
            'location_id': str(plant.current_location_id) if plant.current_location_id else None,
            'location_name': plant.current_location.name if plant.current_location else None,
            'icon_url': _plant_icon_url(plant),
            'grid_width': gw,
            'grid_height': gh,
            'species_name': plant.species.common_name if plant.species else None,
        })
    return result


def get_species_catalog_for_editor() -> list[dict]:
    """Všechny druhy z katalogu – náhledy pro inspiraci v editoru."""
    from django.urls import reverse

    from apps.plants.models import PlantSpecies

    species = PlantSpecies.objects.order_by('category', 'common_name')
    result = []
    for sp in species:
        icon_url = None
        if sp.icon:
            icon_url = sp.icon.url
        elif sp.default_image:
            icon_url = sp.default_image.url
        result.append({
            'id': str(sp.pk),
            'name': sp.common_name,
            'latin_name': sp.latin_name,
            'category': sp.category or 'ostatní',
            'icon_url': icon_url,
            'photo_url': sp.default_image.url if sp.default_image else icon_url,
            'edit_url': reverse('plants:species_update', kwargs={'pk': sp.pk}),
            'grid_width': sp.grid_width,
            'grid_height': sp.grid_height,
            'environment': sp.get_environment_display() if sp.environment else '',
            'sunlight': sp.get_sunlight_display() if sp.sunlight else '',
            'difficulty': sp.get_difficulty_display() if sp.difficulty else '',
        })
    return result


def cells_occupied_by(x: int, y: int, grid_width: int, grid_height: int) -> set[tuple[int, int]]:
    return {
        (x + dx, y + dy)
        for dy in range(grid_height)
        for dx in range(grid_width)
    }
