from django.utils import timezone

from apps.plants.models import EventType, Plant, PlantEvent, PlantPhoto


def create_quick_event(plant: Plant, event_type: str, notes: str = '') -> PlantEvent:
    return PlantEvent.objects.create(
        plant=plant,
        event_type=event_type,
        datetime=timezone.now(),
        notes=notes,
    )


def get_plant_timeline(plant: Plant):
    events = list(
        plant.events.all().values(
            'id', 'event_type', 'datetime', 'notes', 'created_at'
        )
    )
    photos = list(
        plant.photos.all().values('id', 'datetime', 'caption', 'image', 'created_at')
    )
    timeline = []
    for e in events:
        timeline.append({
            'kind': 'event',
            'id': e['id'],
            'datetime': e['datetime'],
            'event_type': e['event_type'],
            'notes': e['notes'],
        })
    for p in photos:
        timeline.append({
            'kind': 'photo',
            'id': p['id'],
            'datetime': p['datetime'],
            'caption': p['caption'],
            'image': p['image'],
        })
    timeline.sort(key=lambda x: x['datetime'], reverse=True)
    return timeline


def get_last_event(plant: Plant, event_type: str):
    return plant.events.filter(event_type=event_type).first()


def upload_photos(plant: Plant, images, caption: str = ''):
    now = timezone.now()
    created = []
    for image in images:
        photo = PlantPhoto.objects.create(
            plant=plant,
            image=image,
            datetime=now,
            caption=caption,
        )
        created.append(photo)
    return created
