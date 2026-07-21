from django.urls import path

from apps.calendar_app.views import (
    CalendarView,
    TaskCompleteView,
    TaskCreateView,
    TaskDeleteView,
    TaskUpdateView,
)

app_name = 'calendar'

urlpatterns = [
    path('', CalendarView.as_view(), name='index'),
    path('novy/', TaskCreateView.as_view(), name='task_create'),
    path('<uuid:pk>/upravit/', TaskUpdateView.as_view(), name='task_update'),
    path('<uuid:pk>/smazat/', TaskDeleteView.as_view(), name='task_delete'),
    path('<uuid:pk>/hotovo/', TaskCompleteView.as_view(), name='task_complete'),
]
