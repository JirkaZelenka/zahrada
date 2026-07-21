from apps.garden.models import GardenLayout, GardenObject, Location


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
