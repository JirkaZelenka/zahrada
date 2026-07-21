from django.urls import path

from apps.plants.views import (
    PlantCreateView,
    PlantDeleteView,
    PlantDetailView,
    PlantEventCreateView,
    PlantListView,
    PlantPhotoUploadView,
    PlantSpeciesCreateView,
    PlantSpeciesUpdateView,
    PlantUpdateView,
    QuickEventView,
    SpeciesGenerateImagesView,
)

app_name = 'plants'

urlpatterns = [
    path('', PlantListView.as_view(), name='list'),
    path('nova/', PlantCreateView.as_view(), name='create'),
    path('druh/novy/', PlantSpeciesCreateView.as_view(), name='species_create'),
    path('druh/<uuid:pk>/upravit/', PlantSpeciesUpdateView.as_view(), name='species_update'),
    path('druh/generovat-obrazky/', SpeciesGenerateImagesView.as_view(), name='species_generate_images'),
    path('<uuid:pk>/', PlantDetailView.as_view(), name='detail'),
    path('<uuid:pk>/upravit/', PlantUpdateView.as_view(), name='update'),
    path('<uuid:pk>/smazat/', PlantDeleteView.as_view(), name='delete'),
    path('<uuid:pk>/rychla/<str:event_type>/', QuickEventView.as_view(), name='quick_event'),
    path('<uuid:plant_pk>/udalost/', PlantEventCreateView.as_view(), name='event_create'),
    path('<uuid:pk>/fotky/', PlantPhotoUploadView.as_view(), name='photo_upload'),
]
