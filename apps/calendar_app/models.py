from django.conf import settings
from django.db import models

from apps.core.models import SoftDeleteModel, TimestampedModel, UUIDModel


class RepeatInterval(models.TextChoices):
    NONE = 'none', 'Bez opakování'
    WEEKLY = 'weekly', 'Týdně'
    MONTHLY = 'monthly', 'Měsíčně'
    YEARLY = 'yearly', 'Ročně'


class CalendarTask(UUIDModel, SoftDeleteModel, TimestampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='calendar_tasks',
        verbose_name='vlastník',
    )
    plant = models.ForeignKey(
        'plants.Plant',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='tasks',
        verbose_name='rostlina',
    )
    title = models.CharField('název', max_length=200)
    description = models.TextField('popis', blank=True)
    due_date = models.DateField('termín')
    repeat = models.CharField(
        'opakování',
        max_length=10,
        choices=RepeatInterval.choices,
        default=RepeatInterval.NONE,
    )
    completed_at = models.DateTimeField('dokončeno', null=True, blank=True)

    class Meta:
        verbose_name = 'úkol'
        verbose_name_plural = 'úkoly'
        ordering = ['due_date', 'title']

    def __str__(self):
        return self.title

    @property
    def is_completed(self):
        return self.completed_at is not None

    @property
    def is_overdue(self):
        from django.utils import timezone
        if self.is_completed:
            return False
        return self.due_date < timezone.localdate()
