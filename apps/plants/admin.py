from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from apps.calendar_app.models import CalendarTask
from apps.garden.models import GardenLayout, GardenObject, Location
from apps.plants.models import Plant, PlantEvent, PlantPhoto, PlantSpecies

admin.site.register(PlantSpecies)
admin.site.register(Plant)
admin.site.register(PlantEvent)
admin.site.register(PlantPhoto)
admin.site.register(Location)
admin.site.register(GardenLayout)
admin.site.register(GardenObject)
admin.site.register(CalendarTask)
