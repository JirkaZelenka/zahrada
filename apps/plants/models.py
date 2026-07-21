from django.conf import settings
from django.db import models

from apps.core.models import SoftDeleteModel, TimestampedModel, UUIDModel


class Sunlight(models.TextChoices):
    FULL_SUN = 'full_sun', 'Plné slunce'
    PARTIAL_SHADE = 'partial_shade', 'Polostín'
    SHADE = 'shade', 'Stín'


class Environment(models.TextChoices):
    INDOOR = 'indoor', 'Interiér'
    OUTDOOR = 'outdoor', 'Exteriér'
    BOTH = 'both', 'Obojí'


class PlantSpecies(UUIDModel, TimestampedModel):
    common_name = models.CharField('běžný název', max_length=200)
    latin_name = models.CharField('latinský název', max_length=200, blank=True)
    description = models.TextField('popis', blank=True)
    sunlight = models.CharField(
        'světlo', max_length=20, choices=Sunlight.choices, blank=True
    )
    watering_description = models.TextField('zalévání', blank=True)
    fertilizing_description = models.TextField('hnojení', blank=True)
    soil = models.CharField('půda', max_length=200, blank=True)
    environment = models.CharField(
        'prostředí', max_length=10, choices=Environment.choices, default=Environment.BOTH
    )
    average_price = models.DecimalField(
        'průměrná cena', max_digits=10, decimal_places=2, null=True, blank=True
    )
    expected_width_cm = models.PositiveIntegerField('šířka (cm)', null=True, blank=True)
    expected_height_cm = models.PositiveIntegerField('výška (cm)', null=True, blank=True)
    default_image = models.ImageField(
        'výchozí obrázek', upload_to='species/', blank=True, null=True
    )

    class Meta:
        verbose_name = 'druh rostliny'
        verbose_name_plural = 'druhy rostlin'
        ordering = ['common_name']

    def __str__(self):
        return self.common_name


class Plant(UUIDModel, SoftDeleteModel, TimestampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='plants',
        verbose_name='vlastník',
    )
    species = models.ForeignKey(
        PlantSpecies,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='plants',
        verbose_name='druh',
    )
    custom_name = models.CharField('vlastní název', max_length=200)
    variety = models.CharField('odrůda', max_length=200, blank=True)
    purchase_date = models.DateField('datum nákupu', null=True, blank=True)
    purchase_price = models.DecimalField(
        'cena nákupu', max_digits=10, decimal_places=2, null=True, blank=True
    )
    purchase_place = models.CharField('místo nákupu', max_length=200, blank=True)
    notes = models.TextField('poznámky', blank=True)
    current_location = models.ForeignKey(
        'garden.Location',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='plants',
        verbose_name='aktuální lokace',
    )
    tags = models.ManyToManyField(
        'Tag',
        blank=True,
        related_name='plants',
        verbose_name='štítky',
    )
    alive = models.BooleanField('živá', default=True)

    class Meta:
        verbose_name = 'rostlina'
        verbose_name_plural = 'rostliny'
        ordering = ['custom_name']

    def __str__(self):
        return self.custom_name

    @property
    def display_name(self):
        if self.species:
            return f'{self.custom_name} ({self.species.common_name})'
        return self.custom_name


DEFAULT_TAGS = [
    'okrasné',
    'bylinky',
    'trvalky',
    'letničky',
    'pokojové',
    'zelenina',
    'ovoce',
    'sukulenty',
    'keře',
    'stromy',
]


class Tag(UUIDModel, TimestampedModel):
    name = models.CharField('název', max_length=50, unique=True)
    slug = models.SlugField('slug', max_length=60, unique=True)

    class Meta:
        verbose_name = 'štítek'
        verbose_name_plural = 'štítky'
        ordering = ['name']

    def __str__(self):
        return self.name

    @classmethod
    def ensure_defaults(cls):
        from django.utils.text import slugify

        for name in DEFAULT_TAGS:
            cls.objects.get_or_create(
                slug=slugify(name, allow_unicode=True),
                defaults={'name': name},
            )

class EventType(models.TextChoices):
    WATERING = 'watering', 'Zalito'
    FERTILIZING = 'fertilizing', 'Hnojeno'
    REPOTTING = 'repotting', 'Přesazeno'
    HARVEST = 'harvest', 'Sklizeň'
    FLOWERING = 'flowering', 'Rozkvetlo'
    PRUNING = 'pruning', 'Ostříháno'
    DISEASE = 'disease', 'Nemoc'
    PURCHASE = 'purchase', 'Zakoupeno'
    CUSTOM = 'custom', 'Vlastní'


EVENT_ICONS = {
    EventType.WATERING: '💧',
    EventType.FERTILIZING: '🧴',
    EventType.REPOTTING: '🪴',
    EventType.HARVEST: '🍅',
    EventType.FLOWERING: '🌼',
    EventType.PRUNING: '✂️',
    EventType.DISEASE: '🦠',
    EventType.PURCHASE: '🌱',
    EventType.CUSTOM: '📝',
}


class PlantEvent(UUIDModel, TimestampedModel):
    plant = models.ForeignKey(
        Plant, on_delete=models.CASCADE, related_name='events', verbose_name='rostlina'
    )
    event_type = models.CharField(
        'typ', max_length=20, choices=EventType.choices
    )
    datetime = models.DateTimeField('datum a čas')
    notes = models.TextField('poznámky', blank=True)

    class Meta:
        verbose_name = 'událost'
        verbose_name_plural = 'události'
        ordering = ['-datetime']

    def __str__(self):
        return f'{self.get_event_type_display()} – {self.plant}'

    @property
    def icon(self):
        return EVENT_ICONS.get(self.event_type, '📝')


class PlantPhoto(UUIDModel, TimestampedModel):
    plant = models.ForeignKey(
        Plant, on_delete=models.CASCADE, related_name='photos', verbose_name='rostlina'
    )
    image = models.ImageField('obrázek', upload_to='plants/%Y/%m/')
    datetime = models.DateTimeField('datum a čas')
    caption = models.CharField('popisek', max_length=300, blank=True)

    class Meta:
        verbose_name = 'fotografie'
        verbose_name_plural = 'fotografie'
        ordering = ['-datetime']

    def __str__(self):
        return f'Foto {self.plant} – {self.datetime:%d.%m.%Y}'
