from datetime import date, timedelta

from django.utils import timezone

from apps.calendar_app.models import CalendarTask, RepeatInterval


def get_today_tasks(user):
    today = timezone.localdate()
    return CalendarTask.objects.filter(
        owner=user,
        due_date=today,
        completed_at__isnull=True,
    ).select_related('plant')


def get_overdue_tasks(user):
    today = timezone.localdate()
    return CalendarTask.objects.filter(
        owner=user,
        due_date__lt=today,
        completed_at__isnull=True,
    ).select_related('plant').order_by('due_date')


def get_upcoming_tasks(user, days: int = 7):
    today = timezone.localdate()
    end = today + timedelta(days=days)
    return CalendarTask.objects.filter(
        owner=user,
        due_date__gte=today,
        due_date__lte=end,
        completed_at__isnull=True,
    ).select_related('plant').order_by('due_date')


def get_month_tasks(user, year: int, month: int):
    return CalendarTask.objects.filter(
        owner=user,
        due_date__year=year,
        due_date__month=month,
    ).select_related('plant').order_by('due_date')


def complete_task(task: CalendarTask) -> CalendarTask:
    task.completed_at = timezone.now()
    task.save(update_fields=['completed_at', 'updated_at'])
    return task


def create_next_repeat(task: CalendarTask) -> CalendarTask | None:
    if task.repeat == RepeatInterval.NONE:
        return None

    delta_map = {
        RepeatInterval.WEEKLY: timedelta(weeks=1),
        RepeatInterval.MONTHLY: timedelta(days=30),
        RepeatInterval.YEARLY: timedelta(days=365),
    }
    delta = delta_map.get(task.repeat)
    if not delta:
        return None

    return CalendarTask.objects.create(
        owner=task.owner,
        plant=task.plant,
        title=task.title,
        description=task.description,
        due_date=task.due_date + delta,
        repeat=task.repeat,
    )
