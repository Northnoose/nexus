"""Task C migration: reads the legacy equipment export in data/raw/ and writes data/clean/."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Importer utstyrseksporten fra data/raw/ og skriv equipment.csv og rejected-rows.csv til data/clean/."

    def handle(self, *args, **options):
        """Check the raw export exists, then stop: the cleaning rules are not written yet."""
        raw = settings.LEGACY_RAW_DIR / "equipment-export.csv"
        if not raw.exists():
            raise CommandError(f"Fant ikke {raw}")
        raise CommandError("import_legacy er ikke implementert ennå. Se docs/c-data-migration/README.md.")
