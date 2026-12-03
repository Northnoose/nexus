"""Task C migration: reads the legacy equipment export in data/raw/, judges it by the rules in ADR 0021-0030, and loads the clean rows into the database and writes data/clean/ once (ADR 0020, 0034)."""
import csv
import re
from dataclasses import dataclass, field

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Department, Location
from audit.actor import IMPORT, acting_as
from inventory.models import Category, Equipment

User = get_user_model()
INTEGER = re.compile(r"-?[0-9]+")
EXPORT_STATUSES = {"active": Equipment.IN_USE, "available": Equipment.AVAILABLE, "retired": Equipment.RETIRED}

EXPORT_COLUMNS = ["ID", "Utstyr", "Lokasjon", "Ansvarlig", "Status"]
EQUIPMENT_COLUMNS = ["gammel_id", "kategori", "lokasjon", "status", "tildelt", "ansvarlig_avdeling", "merknad"]
REJECTED_COLUMNS = ["linje", *EXPORT_COLUMNS, "grunner"]


@dataclass
class Judgement:
    """One export row as judged: what it maps to, the reasons to reject it, and the notes to keep.

    legacy_id is None when the ID is invalid or collides, so the row shares it with no other row.
    """

    legacy_id: int | None
    category: str
    location: Location | None
    status: str | None
    user: User | None
    department: Department | None
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def note(self):
        """The notes as one merknad, separated by «; »."""
        return "; ".join(self.notes)

    def row(self):
        """The accepted row as written to equipment.csv."""
        return {
            "gammel_id": self.legacy_id,
            "kategori": self.category,
            "lokasjon": self.location.name,
            "status": dict(Equipment.STATUSES)[self.status],
            "tildelt": self.user.username if self.user else "",
            "ansvarlig_avdeling": self.department.name if self.department else "",
            "merknad": self.note,
        }

    def equipment(self, category):
        """The accepted row as unsaved Equipment in the given category."""
        return Equipment(
            category=category, legacy_id=self.legacy_id, location=self.location, status=self.status,
            assigned_to=self.user, responsible_department=self.department, note=self.note,
        )


def by_name(objects, name):
    """Map each object's casefolded name attribute to the objects with that name."""
    found = {}
    for obj in objects:
        found.setdefault(getattr(obj, name).casefold(), []).append(obj)
    return found


def judge(values, lookups):
    """Judge one export row with trimmed values by its own fields (ADR 0021, 0022, 0024-0030).

    A new category is added to the lookups, so later spellings of it get the first one's name (0025).
    """
    reasons, notes = [], []
    raw_id, category, location_name, holder = values["ID"], values["Utstyr"], values["Lokasjon"], values["Ansvarlig"]
    legacy_id = int(raw_id) if INTEGER.fullmatch(raw_id) else None
    if not legacy_id:
        reasons.append(f"ugyldig ID '{raw_id}'")
        legacy_id = None
    elif legacy_id < 0:
        legacy_id = -legacy_id
        notes.append(f"Opprinnelig ID {raw_id}")
        if legacy_id in lookups["ids"]:
            reasons.append(f"negativ ID '{raw_id}' kolliderer med ID {legacy_id}")
            legacy_id = None
    if category:
        category = lookups["categories"].setdefault(category.casefold(), category[:1].upper() + category[1:])
    else:
        reasons.append("mangler kategori")
    location = lookups["locations"].get(location_name.casefold())
    if not location:
        reasons.append(f"ukjent lokasjon '{location_name}'")
    status = EXPORT_STATUSES.get(values["Status"].casefold())
    if not status:
        reasons.append(f"ukjent status '{values['Status']}'")
    department, user = None, None
    if status == Equipment.RETIRED:
        if holder:
            notes.append(f"Ansvarlig i gammelt register: {holder}")
    elif not holder:
        if status == Equipment.IN_USE:
            reasons.append("«Ansvarlig» er tom for utstyr i bruk")
    elif department := lookups["departments"].get(holder.casefold()):
        pass
    elif status == Equipment.AVAILABLE:
        reasons.append("person i «Ansvarlig» for ledig utstyr")
    else:
        users = lookups["users"].get(holder.casefold(), [])
        if len(users) == 1:
            user = users[0]
        else:
            reasons.append(f"ansvarlig '{holder}' gir {len(users)} treff")
    return Judgement(
        legacy_id=legacy_id,
        category=category,
        location=location[0] if location else None,
        status=status,
        user=user,
        department=department[0] if department else None,
        reasons=reasons,
        notes=notes,
    )


def judge_same_ids(judged, export):
    """Apply ADR 0023 to rows sharing a legacy ID: reject repeats and contradictions, note distinct units."""
    seen, by_id = set(), {}
    for judgement, values in zip(judged, export):
        if judgement.legacy_id is None:
            continue
        unit = (judgement.legacy_id, values["Utstyr"].casefold(), values["Lokasjon"].casefold())
        full = (*unit, values["Ansvarlig"].casefold(), values["Status"].casefold())
        if full in seen:
            judgement.reasons.append(f"dobbeltregistrering av ID {judgement.legacy_id}")
            continue
        seen.add(full)
        by_id.setdefault(judgement.legacy_id, []).append((unit, judgement))
    for legacy_id, group in by_id.items():
        for unit, judgement in group:
            same_unit = sum(1 for other, _ in group if other == unit)
            if same_unit > 1:
                judgement.reasons.append(f"motstridende registreringer for ID {legacy_id}")
            if same_unit < len(group):
                judgement.notes.insert(0, f"Gammel ID {legacy_id} brukt på to enheter i gammelt register")


def model_errors(judgement):
    """The reasons the models would refuse an otherwise accepted row, such as an ID out of range or a too long category, so the row is rejected instead of stopping the load."""
    reasons = []
    try:
        Category._meta.get_field("name").clean(judgement.category, None)
    except ValidationError as error:
        reasons.extend(f"kategori: {message}" for message in error.messages)
    try:
        judgement.equipment(None).full_clean(exclude=["category"])
    except ValidationError as error:
        reasons.extend(error.messages)
    return reasons


def first_line(reader, row):
    """The export line a row starts on: DictReader skips blank lines and a quoted value may span lines, so count back from the line the row ended on."""
    values = [value for value in row.values() if isinstance(value, str)] + list(row.get(None) or [])
    return reader.line_num - sum(value.count("\n") for value in values)


def write_csv(path, columns, rows):
    """Write rows of dicts to path, replacing what was there."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load(accepted):
    """Create the equipment and any new categories in one transaction, logged with actor «import»; equipment the model's validation refuses stops the whole load (ADR 0012, 0020, 0025)."""
    with transaction.atomic(), acting_as(IMPORT):
        for judgement in accepted:
            category = (
                Category.objects.filter(name__iexact=judgement.category).first()
                or Category.objects.create(name=judgement.category)
            )
            equipment = judgement.equipment(category)
            try:
                equipment.full_clean()
            except ValidationError as error:
                raise CommandError(
                    f"Utstyret med gammel ID {judgement.legacy_id} ble avvist av modellen: "
                    f"{'; '.join(error.messages)}. Ingenting ble lastet inn i databasen, og ingen filer ble skrevet."
                ) from error
            equipment.save()


class Command(BaseCommand):
    help = (
        "Importer utstyrseksporten fra data/raw/: last utstyret inn i databasen og skriv equipment.csv og "
        "rejected-rows.csv til data/clean/, én gang."
    )

    def handle(self, *args, **options):
        """Read the export, judge every row, load the clean rows and then write both CSV files; when the import is already loaded, change nothing, so the files keep describing what was loaded."""
        if Equipment.objects.filter(legacy_id__isnull=False).exists():
            self.stdout.write(
                "Importen er allerede lastet inn, fordi det finnes utstyr med gammel ID. Ingenting ble lastet inn "
                "eller skrevet, og filene i data/clean/ viser fortsatt importen som ble lastet inn."
            )
            return
        raw = settings.LEGACY_RAW_DIR / "equipment-export.csv"
        if not raw.exists():
            raise CommandError(f"Fant ikke {raw}")
        try:
            with open(raw, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                missing = [column for column in EXPORT_COLUMNS if column not in (reader.fieldnames or [])]
                if missing:
                    raise CommandError(
                        f"Eksporten mangler kolonnene {', '.join(missing)}. Fant {reader.fieldnames}. "
                        "Eksporten må være kommaseparert med kolonnene "
                        f"{', '.join(EXPORT_COLUMNS)}. Ingen filer ble skrevet."
                    )
                originals, lines = [], []
                for row in reader:
                    originals.append(row)
                    lines.append(first_line(reader, row))
        except UnicodeDecodeError as error:
            raise CommandError(
                f"{raw} er ikke UTF-8. Lagre eksporten som «CSV UTF-8» og kjør på nytt. Ingen filer ble skrevet."
            ) from error
        export = [{column: (row.get(column) or "").strip() for column in EXPORT_COLUMNS} for row in originals]
        lookups = {
            "ids": {int(row["ID"]) for row in export if INTEGER.fullmatch(row["ID"])},
            "locations": by_name(Location.objects.all(), "name"),
            "departments": by_name(Department.objects.all(), "name"),
            "users": by_name(User.objects.filter(is_active=True), "first_name"),
            "categories": {key: found[0].name for key, found in by_name(Category.objects.all(), "name").items()},
        }
        judged = [judge(values, lookups) for values in export]
        for judgement, original in zip(judged, originals):
            if None in original:
                judgement.reasons.append(f"{len(original[None])} verdi(er) for mye")
        judge_same_ids(judged, export)
        for judgement in judged:
            if not judgement.reasons:
                judgement.reasons.extend(model_errors(judgement))
        rejected, accepted = [], []
        for line, judgement, original in zip(lines, judged, originals):
            if judgement.reasons:
                rejected.append({
                    "linje": line, **{column: original.get(column) or "" for column in EXPORT_COLUMNS},
                    "grunner": "; ".join(judgement.reasons),
                })
            else:
                accepted.append(judgement)
        load(accepted)
        clean = settings.LEGACY_CLEAN_DIR
        clean.mkdir(parents=True, exist_ok=True)
        write_csv(clean / "equipment.csv", EQUIPMENT_COLUMNS, [judgement.row() for judgement in accepted])
        write_csv(clean / "rejected-rows.csv", REJECTED_COLUMNS, rejected)
        self.stdout.write(f"{len(accepted)} importert, {len(rejected)} avvist. Lastet inn i databasen.")
