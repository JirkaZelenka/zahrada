from django.contrib import admin

from apps.calendar_app.models import CalendarTask
from apps.garden.models import GardenLayout, GardenObject, Location
from apps.plants.models import Plant, PlantEvent, PlantPhoto, PlantSpecies, Tag

admin.site.register(PlantSpecies)
admin.site.register(Tag)
admin.site.register(Plant)
admin.site.register(PlantEvent)
admin.site.register(PlantPhoto)
admin.site.register(Location)
admin.site.register(GardenLayout)
admin.site.register(GardenObject)
admin.site.register(CalendarTask)
