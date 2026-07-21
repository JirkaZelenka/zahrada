from django.conf import settings
from django.db import models

from apps.core.models import SoftDeleteModel, TimestampedModel, UUIDModel


class Location(UUIDModel, SoftDeleteModel, TimestampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='locations',
        verbose_name='vlastník',
    )
    name = models.CharField('název', max_length=200)
    description = models.TextField('popis', blank=True)

    class Meta:
        verbose_name = 'lokace'
        verbose_name_plural = 'lokace'
        ordering = ['name']

    def __str__(self):
        return self.name


class GardenLayout(UUIDModel, TimestampedModel):
    location = models.ForeignKey(
        Location,
        on_delete=models.CASCADE,
        related_name='layouts',
        verbose_name='lokace',
    )
    name = models.CharField('název', max_length=200)
    width = models.PositiveIntegerField('šířka (buňky)', default=10)
    height = models.PositiveIntegerField('výška (buňky)', default=10)

    class Meta:
        verbose_name = 'plán zahrady'
        verbose_name_plural = 'plány zahrad'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.location.name} – {self.name}'


class GardenObject(UUIDModel, TimestampedModel):
    layout = models.ForeignKey(
        GardenLayout,
        on_delete=models.CASCADE,
        related_name='garden_objects',
        verbose_name='plán',
    )
    plant = models.OneToOneField(
        'plants.Plant',
        on_delete=models.CASCADE,
        related_name='garden_object',
        verbose_name='rostlina',
    )
    x = models.PositiveIntegerField('x')
    y = models.PositiveIntegerField('y')
    rotation = models.PositiveIntegerField('rotace', default=0)
    grid_width = models.PositiveSmallIntegerField('šířka (buňky)', default=1)
    grid_height = models.PositiveSmallIntegerField('výška (buňky)', default=1)

    class Meta:
        verbose_name = 'objekt v plánu'
        verbose_name_plural = 'objekty v plánu'

    def __str__(self):
        return f'{self.plant} @ ({self.x}, {self.y})'

    def occupied_cells(self) -> list[tuple[int, int]]:
        return [
            (self.x + dx, self.y + dy)
            for dy in range(self.grid_height)
            for dx in range(self.grid_width)
        ]
