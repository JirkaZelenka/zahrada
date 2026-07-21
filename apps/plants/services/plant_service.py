from django.utils import timezone
from django.utils.text import slugify

from apps.plants.models import Environment, EventType, Plant, PlantEvent, PlantPhoto, Tag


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


def suggest_tags_for_plant(plant: Plant) -> list[Tag]:
    """Navrhne výchozí štítky podle druhu / názvu – uživatel je může upravit."""
    Tag.ensure_defaults()
    names: set[str] = set()
    text = ' '.join(
        filter(
            None,
            [
                plant.custom_name,
                plant.variety,
                plant.species.common_name if plant.species else '',
                plant.species.latin_name if plant.species else '',
                plant.notes,
            ],
        )
    ).lower()

    mapping = [
        (['bylink', 'bazalk', 'mát', 'petržel', 'pažit', 'rozmaryn', 'rozmarýn', 'tymján'], 'bylinky'),
        (['rajč', 'paprik', 'okurk', 'salát', 'cuket', 'mrkev', 'zelenin'], 'zelenina'),
        (['citron', 'pomeranč', 'jahod', 'malin', 'ostružin', 'jablon', 'hrušeň', 'ovoc'], 'ovoce'),
        (['sukulent', 'kaktus', 'aloe', 'echever'], 'sukulenty'),
        (['levandul', 'růže', 'petúni', 'muškát', 'okras'], 'okrasné'),
        (['trval'], 'trvalky'),
        (['letnič'], 'letničky'),
        (['keř'], 'keře'),
        (['strom'], 'stromy'),
    ]
    for keywords, tag_name in mapping:
        if any(k in text for k in keywords):
            names.add(tag_name)

    if plant.species and plant.species.environment == Environment.INDOOR:
        names.add('pokojové')

    if not names and plant.species and plant.species.environment == Environment.OUTDOOR:
        names.add('okrasné')

    if not names:
        return []

    slugs = [slugify(n, allow_unicode=True) for n in names]
    return list(Tag.objects.filter(slug__in=slugs))
