from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.calendar_app.models import CalendarTask, RepeatInterval
from apps.garden.models import Location
from apps.garden.services.layout_service import get_or_create_default_layout
from apps.plants.models import Environment, EventType, Plant, PlantEvent, PlantSpecies, Sunlight


class Command(BaseCommand):
    help = 'Naplní databázi ukázkovými druhy rostlin a daty pro demo uživatele'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='demo', help='Uživatelské jméno')
        parser.add_argument('--password', default='demo1234', help='Heslo')

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            username=options['username'],
            defaults={'email': 'demo@zahrada.local'},
        )
        if created:
            user.set_password(options['password'])
            user.save()
            self.stdout.write(f'Vytvořen uživatel {user.username}')

        species_data = [
            {
                'common_name': 'Rajče cherry',
                'latin_name': 'Solanum lycopersicum',
                'description': 'Cherry rajčata v květináči.',
                'sunlight': Sunlight.FULL_SUN,
                'watering_description': 'Pravidelně, substrát nesmí vyschnout.',
                'fertilizing_description': 'Každé 2 týdny tekuté hnojivo.',
                'environment': Environment.OUTDOOR,
            },
            {
                'common_name': 'Levandule',
                'latin_name': 'Lavandula angustifolia',
                'description': 'Voňavá bylina na slunný balkon.',
                'sunlight': Sunlight.FULL_SUN,
                'watering_description': 'Střídmě – raději sušší než přemokřená.',
                'fertilizing_description': 'Na jaře jednou organické hnojivo.',
                'environment': Environment.OUTDOOR,
            },
            {
                'common_name': 'Citroník',
                'latin_name': 'Citrus limon',
                'description': 'Menší citrus do interiéru / na balkon.',
                'sunlight': Sunlight.FULL_SUN,
                'watering_description': 'Pravidelně, od května častěji.',
                'fertilizing_description': 'Citrusové hnojivo od března do září.',
                'environment': Environment.BOTH,
            },
        ]

        species_map = {}
        for data in species_data:
            sp, _ = PlantSpecies.objects.get_or_create(
                common_name=data['common_name'],
                defaults=data,
            )
            species_map[data['common_name']] = sp

        location, _ = Location.objects.get_or_create(
            owner=user,
            name='Balkon jih',
            defaults={'description': 'Hlavní slunný balkon.'},
        )
        get_or_create_default_layout(location)

        plants_spec = [
            ('Rajče #1', 'Rajče cherry', location),
            ('Levandule u dveří', 'Levandule', location),
            ('Citroník', 'Citroník', location),
        ]

        now = timezone.now()
        for custom_name, species_name, loc in plants_spec:
            plant, created = Plant.objects.get_or_create(
                owner=user,
                custom_name=custom_name,
                defaults={
                    'species': species_map[species_name],
                    'current_location': loc,
                    'purchase_date': date.today() - timedelta(days=60),
                    'purchase_price': 89,
                    'purchase_place': 'Oseva',
                },
            )
            if created:
                PlantEvent.objects.create(
                    plant=plant,
                    event_type=EventType.PURCHASE,
                    datetime=now - timedelta(days=60),
                )
                PlantEvent.objects.create(
                    plant=plant,
                    event_type=EventType.WATERING,
                    datetime=now - timedelta(days=2),
                )

        CalendarTask.objects.get_or_create(
            owner=user,
            title='Ostříhat levanduli',
            defaults={
                'plant': Plant.objects.get(owner=user, custom_name='Levandule u dveří'),
                'due_date': date.today() + timedelta(days=3),
                'repeat': RepeatInterval.YEARLY,
            },
        )
        CalendarTask.objects.get_or_create(
            owner=user,
            title='Přihnojit rajčata',
            defaults={
                'plant': Plant.objects.get(owner=user, custom_name='Rajče #1'),
                'due_date': date.today(),
            },
        )

        self.stdout.write(self.style.SUCCESS('Demo data připravena.'))
