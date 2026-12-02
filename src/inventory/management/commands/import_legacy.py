"""Task C migration: reads the legacy equipment export in data/raw/, writes data/clean/ by the rules in ADR 0021-0030, and loads the clean rows into the database once (ADR 0020)."""
import csv
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Department, Location
from audit.actor import IMPORT, acting_as
from inventory.models import Category, Equipment

User = get_user_model()
INTEGER = re.compile(r"-?[0-9]+")
STATUSES = {"active": Equipment.IN_USE, "available": Equipment.AVAILABLE, "retired": Equipment.RETIRED}

EXPORT_COLUMNS = ["ID", "Utstyr", "Lokasjon", "Ansvarlig", "Status"]
EQUIPMENT_COLUMNS = ["gammel_id", "kategori", "lokasjon", "status", "tildelt", "ansvarlig_avdeling", "merknad"]
REJECTED_COLUMNS = ["linje", *EXPORT_COLUMNS, "grunner"]


def by_name(objects, name):
    """Map each object's casefolded name attribute to the objects with that name."""
    found = {}
    for obj in objects:
        found.setdefault(getattr(obj, name).casefold(), []).append(obj)
    return found


def judge(values, db):
    """Judge one export row with trimmed values by its own fields (ADR 0021, 0022, 0024-0030).

    Returns the row for equipment.csv, the reasons to reject it, the notes, and the legacy ID
    it may share with other rows (None when the ID is invalid or collides).
    """
    reasons, notes = [], []
    raw_id, category, location_name, holder = values["ID"], values["Utstyr"], values["Lokasjon"], values["Ansvarlig"]
    legacy_id = int(raw_id) if INTEGER.fullmatch(raw_id) else None
    if legacy_id is None:
        reasons.append(f"ugyldig ID '{raw_id}'")
    elif legacy_id < 0:
        legacy_id = -legacy_id
        notes.append(f"Opprinnelig ID {raw_id}")
        if legacy_id in db["ids"]:
            reasons.append(f"negativ ID '{raw_id}' kolliderer med ID {legacy_id}")
            legacy_id = None
    if not category:
        reasons.append("mangler kategori")
    location = db["locations"].get(location_name.casefold())
    if not location:
        reasons.append(f"ukjent lokasjon '{location_name}'")
    status = STATUSES.get(values["Status"].casefold())
    if not status:
        reasons.append(f"ukjent status '{values['Status']}'")
    department, user = None, None
    if status == Equipment.RETIRED:
        if holder:
            notes.append(f"Ansvarlig i gammelt register: {holder}")
    elif not holder:
        if status == Equipment.IN_USE:
            reasons.append("«Ansvarlig» er tom for utstyr i bruk")
    elif department := db["departments"].get(holder.casefold()):
        pass
    elif status == Equipment.AVAILABLE:
        reasons.append("person i «Ansvarlig» for ledig utstyr")
    else:
        users = db["users"].get(holder.casefold(), [])
        if len(users) == 1:
            user = users[0]
        else:
            reasons.append(f"ansvarlig '{holder}' gir {len(users)} treff")
    existing_category = db["categories"].get(category.casefold())
    row = {
        "gammel_id": legacy_id,
        "kategori": existing_category[0].name if existing_category else category[:1].upper() + category[1:],
        "lokasjon": location[0].name if location else "",
        "status": Equipment(status=status).get_status_display() if status else "",
        "tildelt": user.username if user else "",
        "ansvarlig_avdeling": department[0].name if department else "",
    }
    equipment = {
        "location": location[0] if location else None,
        "status": status,
        "assigned_to": user,
        "responsible_department": department[0] if department else None,
    }
    return {"row": row, "equipment": equipment, "reasons": reasons, "notes": notes, "id": legacy_id}


def judge_same_ids(judged, export):
    """Apply ADR 0023 to rows sharing a legacy ID: reject repeats and contradictions, note distinct units."""
    seen, by_id = set(), {}
    for result, values in zip(judged, export):
        if result["id"] is None:
            continue
        unit = (result["id"], values["Utstyr"].casefold(), values["Lokasjon"].casefold())
        full = (*unit, values["Ansvarlig"].casefold(), values["Status"].casefold())
        if full in seen:
            result["reasons"].append(f"dobbeltregistrering av ID {result['id']}")
            continue
        seen.add(full)
        by_id.setdefault(result["id"], []).append((unit, result))
    for legacy_id, group in by_id.items():
        for unit, result in group:
            same_unit = sum(1 for other, _ in group if other == unit)
            if same_unit > 1:
                result["reasons"].append(f"motstridende registreringer for ID {legacy_id}")
            if same_unit < len(group):
                result["notes"].insert(0, f"Gammel ID {legacy_id} brukt på to enheter i gammelt register")


def write_csv(path, columns, rows):
    """Write rows of dicts to path, replacing what was there."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load(judged):
    """Create the equipment and any new categories in one transaction, logged with actor «import» (ADR 0012, 0020, 0025)."""
    with transaction.atomic(), acting_as(IMPORT):
        for result in judged:
            Equipment.objects.create(
                category=Category.objects.get_or_create(name=result["row"]["kategori"])[0],
                legacy_id=result["id"],
                note="; ".join(result["notes"]),
                **result["equipment"],
            )


class Command(BaseCommand):
    help = (
        "Importer utstyrseksporten fra data/raw/, skriv equipment.csv og rejected-rows.csv til data/clean/ "
        "og last utstyret inn i databasen én gang."
    )

    def handle(self, *args, **options):
        """Read the export, judge every row, rewrite both CSV files, and load the clean rows unless already loaded."""
        raw = settings.LEGACY_RAW_DIR / "equipment-export.csv"
        if not raw.exists():
            raise CommandError(f"Fant ikke {raw}")
        with open(raw, encoding="utf-8-sig", newline="") as f:
            originals = list(csv.DictReader(f))
        export = [{column: (row.get(column) or "").strip() for column in EXPORT_COLUMNS} for row in originals]
        db = {
            "ids": {int(row["ID"]) for row in export if INTEGER.fullmatch(row["ID"])},
            "locations": by_name(Location.objects.all(), "name"),
            "departments": by_name(Department.objects.all(), "name"),
            "users": by_name(User.objects.filter(is_active=True), "first_name"),
            "categories": by_name(Category.objects.all(), "name"),
        }
        judged = [judge(values, db) for values in export]
        judge_same_ids(judged, export)
        equipment, rejected, accepted = [], [], []
        for line, (result, original) in enumerate(zip(judged, originals), start=2):
            if result["reasons"]:
                rejected.append({
                    "linje": line, **{column: original.get(column) or "" for column in EXPORT_COLUMNS},
                    "grunner": "; ".join(result["reasons"]),
                })
            else:
                accepted.append(result)
                equipment.append({**result["row"], "merknad": "; ".join(result["notes"])})
        clean = settings.LEGACY_CLEAN_DIR
        clean.mkdir(parents=True, exist_ok=True)
        write_csv(clean / "equipment.csv", EQUIPMENT_COLUMNS, equipment)
        write_csv(clean / "rejected-rows.csv", REJECTED_COLUMNS, rejected)
        if Equipment.objects.filter(legacy_id__isnull=False).exists():
            loaded = "Innlastingen i databasen ble hoppet over fordi det allerede finnes utstyr med gammel ID."
        else:
            load(accepted)
            loaded = "Lastet inn i databasen."
        self.stdout.write(f"{len(equipment)} importert, {len(rejected)} avvist. {loaded}")
