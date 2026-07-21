from apps.calendar_app.services.task_service import (
    get_overdue_tasks,
    get_today_tasks,
    get_upcoming_tasks,
)
from apps.plants.models import PlantEvent, PlantPhoto


def get_dashboard_context(user):
    return {
        'today_tasks': get_today_tasks(user),
        'overdue_tasks': get_overdue_tasks(user),
        'recent_photos': (
            PlantPhoto.objects.filter(plant__owner=user)
            .select_related('plant')
            .order_by('-datetime')[:8]
        ),
        'recent_events': (
            PlantEvent.objects.filter(plant__owner=user)
            .select_related('plant')
            .order_by('-datetime')[:10]
        ),
        'upcoming_tasks': get_upcoming_tasks(user, days=7),
    }
