from django.urls import path

from apps.garden.views import (
    LayoutDataView,
    LayoutEditorView,
    LayoutSaveView,
    LocationCreateView,
    LocationDeleteView,
    LocationListView,
    LocationUpdateView,
)

app_name = 'garden'

urlpatterns = [
    path('', LocationListView.as_view(), name='location_list'),
    path('nova/', LocationCreateView.as_view(), name='location_create'),
    path('<uuid:pk>/upravit/', LocationUpdateView.as_view(), name='location_update'),
    path('<uuid:pk>/smazat/', LocationDeleteView.as_view(), name='location_delete'),
    path('<uuid:pk>/editor/', LayoutEditorView.as_view(), name='layout_editor'),
    path('<uuid:pk>/editor/ulozit/', LayoutSaveView.as_view(), name='layout_save'),
    path('<uuid:pk>/editor/data/', LayoutDataView.as_view(), name='layout_data'),
]
