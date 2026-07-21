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


def save_layout_objects(layout: GardenLayout, objects_data: list) -> list:
    plant_ids = [obj['plant_id'] for obj in objects_data]
    # Rostlina smí být jen na jedné mřížce — odeber ji z ostatních layoutů.
    if plant_ids:
        GardenObject.objects.filter(plant_id__in=plant_ids).exclude(layout=layout).delete()
    layout.garden_objects.all().delete()
    created = []
    for obj in objects_data:
        garden_obj = GardenObject.objects.create(
            layout=layout,
            plant_id=obj['plant_id'],
            x=obj['x'],
            y=obj['y'],
            rotation=obj.get('rotation', 0),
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
                'x': obj.x,
                'y': obj.y,
                'rotation': obj.rotation,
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
    return [
        {
            'id': str(plant.pk),
            'name': plant.custom_name,
            'location_id': str(plant.current_location_id) if plant.current_location_id else None,
            'location_name': plant.current_location.name if plant.current_location else None,
        }
        for plant in plants
    ]
