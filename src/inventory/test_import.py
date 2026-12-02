"""import_legacy run on hand-made exports in a temporary folder: the two CSV files it writes and the rules in ADR 0021-0030."""
import csv
import io
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings

from accounts.models import Department, Location
from accounts.tests import make_user
from inventory.models import Category

HEADER = "ID,Utstyr,Lokasjon,Ansvarlig,Status\n"
ATTACHED_EXPORT = settings.LEGACY_RAW_DIR / "equipment-export.csv"


class ImportTestCase(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = Path(tmp.name) / "raw"
        self.clean = Path(tmp.name) / "clean"
        self.raw.mkdir()
        settings_override = override_settings(LEGACY_RAW_DIR=self.raw, LEGACY_CLEAN_DIR=self.clean)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def run_import(self, rows):
        """Write the export with the given data lines, run the command and return its output."""
        (self.raw / "equipment-export.csv").write_text(HEADER + "".join(f"{row}\n" for row in rows), encoding="utf-8")
        out = io.StringIO()
        call_command("import_legacy", stdout=out)
        return out.getvalue()

    def read(self, name):
        """The rows of a written CSV file as dicts."""
        with open(self.clean / name, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def equipment(self):
        return self.read("equipment.csv")

    def rejected(self):
        return self.read("rejected-rows.csv")

    def reasons(self):
        """The reasons of each rejected row, by line number."""
        return {row["linje"]: row["grunner"] for row in self.rejected()}


class FilesTests(ImportTestCase):
    def test_writes_both_files_with_the_columns_from_the_spec(self):
        self.run_import([])
        self.assertEqual(
            (self.clean / "equipment.csv").read_text(encoding="utf-8"),
            "gammel_id,kategori,lokasjon,status,tildelt,ansvarlig_avdeling,merknad\n",
        )
        self.assertEqual(
            (self.clean / "rejected-rows.csv").read_text(encoding="utf-8"),
            "linje,ID,Utstyr,Lokasjon,Ansvarlig,Status,grunner\n",
        )


class AttachedExportTests(ImportTestCase):
    fixtures = ["demo"]

    def run_attached(self):
        """Run the command on a copy of the attached export and return its output."""
        (self.raw / "equipment-export.csv").write_bytes(ATTACHED_EXPORT.read_bytes())
        out = io.StringIO()
        call_command("import_legacy", stdout=out)
        return out.getvalue()

    def test_attached_export_with_demo_data_gives_the_result_in_the_spec(self):
        raw_before = {path.name: path.read_bytes() for path in ATTACHED_EXPORT.parent.iterdir()}
        output = self.run_attached()
        self.assertEqual((self.clean / "equipment.csv").read_text(encoding="utf-8"), (
            "gammel_id,kategori,lokasjon,status,tildelt,ansvarlig_avdeling,merknad\n"
            "1001,Laptop,Oslo,I bruk,erik,,\n"
            "1002,Monitor,Bergen,I bruk,anna,,\n"
            "1003,Printer,Trondheim,Tilgjengelig,,,Gammel ID 1003 brukt på to enheter i gammelt register\n"
            "1003,Laptop,Oslo,I bruk,thomas,,Gammel ID 1003 brukt på to enheter i gammelt register\n"
            "1006,Keyboard,Oslo,Tilgjengelig,,,\n"
            "1008,Laptop,Bergen,Kassert,,,Ansvarlig i gammelt register: Anna\n"
            "1009,Monitor,Oslo,I bruk,erik,,Opprinnelig ID -1009\n"
            "1010,Router,Trondheim,I bruk,,IT,\n"
        ))
        self.assertEqual((self.clean / "rejected-rows.csv").read_text(encoding="utf-8"), (
            "linje,ID,Utstyr,Lokasjon,Ansvarlig,Status,grunner\n"
            "6,1005,,Bergen,Maria,Active,mangler kategori\n"
            "8,1007,Server,Trondheim,IT,Unknown,ukjent status 'Unknown'\n"
        ))
        self.assertIn("8 importert, 2 avvist", output)
        self.assertEqual({path.name: path.read_bytes() for path in ATTACHED_EXPORT.parent.iterdir()}, raw_before)

    def test_two_runs_give_equal_files_and_load_nothing_into_the_database(self):
        self.run_attached()
        first = [(self.clean / name).read_bytes() for name in ("equipment.csv", "rejected-rows.csv")]
        self.run_attached()
        self.assertEqual([(self.clean / name).read_bytes() for name in ("equipment.csv", "rejected-rows.csv")], first)
        self.client.force_login(make_user("it-admin", "IT"))
        self.assertNotContains(self.client.get("/admin/inventory/category/"), "Router")
        self.assertNotContains(self.client.get("/admin/inventory/equipment/"), "Laptop")


class RuleTestCase(ImportTestCase):
    def setUp(self):
        super().setUp()
        self.oslo = Location.objects.create(name="Oslo")
        self.it_dept = Department.objects.create(name="IT")
        self.erik = make_user("erik", first_name="Erik")


class StatusTests(RuleTestCase):
    def test_status_is_translated_whatever_the_case(self):
        self.run_import([
            "1,Laptop,Oslo,Erik,Active",
            "2,Laptop,Oslo,Erik,aCTIVE",
            "3,Laptop,Oslo,,available",
            "4,Laptop,Oslo,,RETIRED",
        ])
        self.assertEqual([row["status"] for row in self.equipment()], ["I bruk", "I bruk", "Tilgjengelig", "Kassert"])
        self.assertEqual(self.rejected(), [])

    def test_a_clean_row_is_written_with_the_values_from_the_database(self):
        self.run_import(["  1001 , Laptop , oslo , erik , Active "])
        self.assertEqual(self.equipment(), [{
            "gammel_id": "1001", "kategori": "Laptop", "lokasjon": "Oslo", "status": "I bruk",
            "tildelt": "erik", "ansvarlig_avdeling": "", "merknad": "",
        }])

    def test_unknown_status_is_rejected(self):
        self.run_import(["1,Server,Oslo,IT,Unknown"])
        self.assertEqual(self.equipment(), [])
        self.assertEqual(self.reasons(), {"2": "ukjent status 'Unknown'"})


class HolderTests(RuleTestCase):
    def test_empty_holder_is_valid_for_available_and_retired_but_not_in_use(self):
        self.run_import(["1,Laptop,Oslo,,Available", "2,Laptop,Oslo,,Retired", "3,Laptop,Oslo,,Active"])
        self.assertEqual([row["gammel_id"] for row in self.equipment()], ["1", "2"])
        self.assertEqual(self.reasons(), {"4": "«Ansvarlig» er tom for utstyr i bruk"})

    def test_person_as_holder_of_available_equipment_is_rejected(self):
        self.run_import(["1,Laptop,Oslo,Erik,Available"])
        self.assertEqual(self.reasons(), {"2": "person i «Ansvarlig» for ledig utstyr"})

    def test_department_name_becomes_responsible_department(self):
        self.run_import(["1,Router,Oslo,it,Active"])
        self.assertEqual(
            [(row["tildelt"], row["ansvarlig_avdeling"]) for row in self.equipment()], [("", "IT")]
        )

    def test_department_name_is_checked_before_first_names(self):
        make_user("it-person", first_name="It")
        self.run_import(["1,Router,Oslo,IT,Active"])
        self.assertEqual(
            [(row["tildelt"], row["ansvarlig_avdeling"]) for row in self.equipment()], [("", "IT")]
        )

    def test_first_name_with_zero_or_several_active_matches_is_rejected(self):
        make_user("anna1", first_name="Anna")
        make_user("anna2", first_name="anna")
        make_user("lise", first_name="Lise", is_active=False)
        self.run_import(["1,Laptop,Oslo,ANNA,Active", "2,Laptop,Oslo,Lise,Active"])
        self.assertEqual(self.reasons(), {
            "2": "ansvarlig 'ANNA' gir 2 treff",
            "3": "ansvarlig 'Lise' gir 0 treff",
        })


class IdTests(RuleTestCase):
    def test_missing_or_non_integer_id_is_rejected(self):
        self.run_import(["abc,Laptop,Oslo,Erik,Active", ",Laptop,Oslo,Erik,Active", "1.5,Laptop,Oslo,Erik,Active"])
        self.assertEqual(self.equipment(), [])
        self.assertEqual(self.reasons(), {"2": "ugyldig ID 'abc'", "3": "ugyldig ID ''", "4": "ugyldig ID '1.5'"})

    def test_negative_id_is_read_as_its_value_with_a_note(self):
        self.run_import(["-7,Laptop,Oslo,,Retired"])
        self.assertEqual(
            [(row["gammel_id"], row["merknad"]) for row in self.equipment()],
            [("7", "Opprinnelig ID -7")],
        )

    def test_negative_id_whose_value_is_used_is_rejected(self):
        self.run_import(["1009,Laptop,Oslo,Erik,Active", "-1009,Monitor,Oslo,Erik,Active"])
        self.assertEqual(
            [(row["gammel_id"], row["merknad"]) for row in self.equipment()], [("1009", "")]
        )
        self.assertEqual(self.reasons(), {"3": "negativ ID '-1009' kolliderer med ID 1009"})


class SameIdTests(RuleTestCase):
    NOTE = "Gammel ID 1003 brukt på to enheter i gammelt register"

    def test_same_id_on_different_category_or_location_imports_both_with_a_note(self):
        Location.objects.create(name="Bergen")
        self.run_import([
            "1003,Printer,Oslo,,Available",
            "1003,Laptop,Oslo,Erik,Active",
            "1003,Laptop,Bergen,,Available",
        ])
        self.assertEqual(self.rejected(), [])
        self.assertEqual([row["merknad"] for row in self.equipment()], [self.NOTE] * 3)

    def test_row_equal_to_an_earlier_row_is_rejected_as_double_registration(self):
        self.run_import(["5,Laptop,Oslo,Erik,Active", "5, laptop ,OSLO,erik,active"])
        self.assertEqual([(row["gammel_id"], row["merknad"]) for row in self.equipment()], [("5", "")])
        self.assertEqual(self.reasons(), {"3": "dobbeltregistrering av ID 5"})

    def test_same_unit_with_different_holder_or_status_rejects_both(self):
        self.run_import([
            "6,Laptop,Oslo,Erik,Active", "6,Laptop,Oslo,,Available",
            "7,Laptop,Oslo,Erik,Active", "7,Laptop,Oslo,IT,Active",
        ])
        self.assertEqual(self.equipment(), [])
        self.assertEqual(self.reasons(), {
            "2": "motstridende registreringer for ID 6", "3": "motstridende registreringer for ID 6",
            "4": "motstridende registreringer for ID 7", "5": "motstridende registreringer for ID 7",
        })


class RetiredTests(RuleTestCase):
    def test_retired_row_is_never_linked_and_keeps_the_holder_in_the_note(self):
        self.run_import(["1,Laptop,Oslo,Erik,Retired", "2,Laptop,Oslo,Ukjent,retired"])
        self.assertEqual(self.rejected(), [])
        self.assertEqual(
            [(row["status"], row["tildelt"], row["ansvarlig_avdeling"], row["merknad"]) for row in self.equipment()],
            [
                ("Kassert", "", "", "Ansvarlig i gammelt register: Erik"),
                ("Kassert", "", "", "Ansvarlig i gammelt register: Ukjent"),
            ],
        )


class CategoryTests(RuleTestCase):
    def test_category_matches_existing_whatever_the_case_and_new_ones_get_a_capital(self):
        Category.objects.create(name="Laptop")
        self.run_import(["1,laptop,Oslo,,Available", "2,router,Oslo,IT,Active"])
        self.assertEqual([row["kategori"] for row in self.equipment()], ["Laptop", "Router"])


class RejectedRowTests(RuleTestCase):
    def test_rejected_row_has_line_number_original_values_and_every_reason(self):
        self.run_import(["1,Laptop,Oslo,Erik,Active", " 2 ,, Narvik ,Erik, Lost "])
        self.assertEqual(self.rejected(), [{
            "linje": "3", "ID": " 2 ", "Utstyr": "", "Lokasjon": " Narvik ", "Ansvarlig": "Erik", "Status": " Lost ",
            "grunner": "mangler kategori; ukjent lokasjon 'Narvik'; ukjent status 'Lost'",
        }])
        self.assertEqual([row["gammel_id"] for row in self.equipment()], ["1"])

    def test_empty_location_is_unknown(self):
        self.run_import(["1,Laptop,,Erik,Active"])
        self.assertEqual(self.reasons(), {"2": "ukjent lokasjon ''"})
