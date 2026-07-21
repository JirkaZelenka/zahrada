import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from apps.plants.models import PlantSpecies
from apps.plants.services.species_assets import save_species_assets

CATALOG_PATH = Path(__file__).resolve().parent.parent / 'data' / 'species_catalog.json'
ASSETS_DIR = Path(__file__).resolve().parent.parent / 'data' / 'generated_assets'


def _clear_field_file(field) -> None:
    """Smaže soubor na disku a vyprázdní ImageField (bez uložení instance)."""
    if not field:
        return
    field.delete(save=False)


def _assign_image(field, source_path: Path, filename: str) -> None:
    """Nahradí obrázek souborem s přesným názvem (bez Django suffixů)."""
    _clear_field_file(field)
    upload_to = field.field.upload_to
    if callable(upload_to):
        rel = upload_to(field.instance, filename)
    else:
        rel = f'{str(upload_to).rstrip("/")}/{filename}'
    if default_storage.exists(rel):
        default_storage.delete(rel)
    with source_path.open('rb') as fh:
        field.save(filename, File(fh), save=False)


class Command(BaseCommand):
    help = 'Načte katalog ~50 druhů rostlin, vygeneruje fotky/ikony a uloží je do DB'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-images',
            action='store_true',
            help='Přeskočí generování obrázků (pouze data)',
        )
        parser.add_argument(
            '--force-images',
            action='store_true',
            help='Přegeneruje obrázky i u existujících druhů',
        )
        parser.add_argument(
            '--cleanup-orphans',
            action='store_true',
            help='Po seedu smaže nepoužívané soubory ve media/species/',
        )

    def handle(self, *args, **options):
        with CATALOG_PATH.open(encoding='utf-8') as fh:
            catalog = json.load(fh)

        created = updated = 0
        for entry in catalog:
            slug = entry['slug']
            defaults = {
                'latin_name': entry.get('latin_name', ''),
                'description': entry.get('description', ''),
                'category': entry.get('category', ''),
                'sunlight': entry.get('sunlight', ''),
                'watering_description': entry.get('watering_description', ''),
                'fertilizing_description': entry.get('fertilizing_description', ''),
                'soil': entry.get('soil', ''),
                'temperature': entry.get('temperature', ''),
                'difficulty': entry.get('difficulty', ''),
                'environment': entry.get('environment', 'both'),
                'average_price': (
                    Decimal(str(entry['average_price']))
                    if entry.get('average_price') is not None
                    else None
                ),
                'expected_width_cm': entry.get('expected_width_cm'),
                'expected_height_cm': entry.get('expected_height_cm'),
                'grid_width': entry.get('grid_width', 1),
                'grid_height': entry.get('grid_height', 1),
                'icon_style': entry.get('icon_style', 'leafy'),
                'icon_color': entry.get('icon_color', '#4CAF50'),
            }
            species, was_created = PlantSpecies.objects.update_or_create(
                common_name=entry['common_name'],
                defaults=defaults,
            )
            if was_created:
                created += 1
            else:
                updated += 1

            if options['skip_images']:
                continue

            needs_images = (
                options['force_images']
                or not species.default_image
                or not species.icon
                or self._has_messy_filename(species)
            )
            if not needs_images:
                continue

            photo_path, icon_path = save_species_assets(
                slug=slug,
                style=species.icon_style or 'leafy',
                color_hex=species.icon_color or '#4CAF50',
                name=species.common_name,
                output_dir=ASSETS_DIR,
            )
            # Čisté názvy: species/photos/{slug}.png a species/icons/{slug}.png
            _assign_image(species.default_image, photo_path, f'{slug}.png')
            _assign_image(species.icon, icon_path, f'{slug}.png')
            species.save()

        if options['cleanup_orphans'] or options['force_images']:
            removed = self._cleanup_orphan_media()
            self.stdout.write(f'Smazáno {removed} nepoužívaných souborů v media/species/.')

        self.stdout.write(
            self.style.SUCCESS(
                f'Katalog hotov: {created} nových, {updated} aktualizovaných '
                f'(celkem {len(catalog)} druhů).'
            )
        )

    @staticmethod
    def _has_messy_filename(species: PlantSpecies) -> bool:
        """True, pokud soubor obsahuje _icon/_photo/Django hash suffix."""
        for field in (species.default_image, species.icon):
            if not field:
                continue
            name = Path(field.name).name
            stem = Path(name).stem
            if '_icon' in stem or '_photo' in stem or '_' in stem:
                return True
        return False

    @staticmethod
    def _cleanup_orphan_media() -> int:
        """Nechá jen soubory, na které odkazuje DB."""
        keep = set()
        for sp in PlantSpecies.objects.all():
            if sp.default_image:
                keep.add(Path(sp.default_image.path).resolve())
            if sp.icon:
                keep.add(Path(sp.icon.path).resolve())

        media_root = Path(settings.MEDIA_ROOT) / 'species'
        removed = 0
        if not media_root.exists():
            return 0
        for path in media_root.rglob('*'):
            if not path.is_file():
                continue
            if path.resolve() not in keep:
                path.unlink(missing_ok=True)
                removed += 1

        # Vyčisti i staré flat generated_assets (před podsložkami)
        if ASSETS_DIR.exists():
            for path in ASSETS_DIR.glob('*_photo.png'):
                path.unlink(missing_ok=True)
            for path in ASSETS_DIR.glob('*_icon.png'):
                path.unlink(missing_ok=True)
            for path in ASSETS_DIR.glob('_preview_*.png'):
                path.unlink(missing_ok=True)

        return removed
