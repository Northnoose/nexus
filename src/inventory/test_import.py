"""import_legacy run on hand-made exports in a temporary folder: the two CSV files it writes and the rules in ADR 0021-0030."""
import csv
import io
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import CommandError, call_command
from django.db.models.signals import post_save
from django.test import TestCase, override_settings

from accounts.models import Department, Location
from accounts.tests import make_user
from audit.tests import log_rows
from inventory.models import Category, Equipment

HEADER = "ID,Utstyr,Lokasjon,Ansvarlig,Status\n"
ATTACHED_EXPORT = settings.LEGACY_RAW_DIR / "equipment-export.csv"
CHECKED_IN_CLEAN = settings.LEGACY_CLEAN_DIR
EQUIPMENT_URL = "/admin/inventory/equipment/"


def equipment_rows(client, **filters):
    """The equipment list in the admin, Kassert included, as (legacy ID, category, status, location, assigned, department, note) rows."""
    response = client.get(EQUIPMENT_URL, {"status": "all", **filters})
    assert response.status_code == 200, response.status_code
    return [
        (e.legacy_id, str(e.category), e.get_status_display(), str(e.location),
         e.assigned_to.username if e.assigned_to else "", str(e.responsible_department or ""), e.note)
        for e in response.context["cl"].result_list
    ]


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

    def test_it_sees_the_eight_imported_equipment_in_the_admin(self):
        output = self.run_attached()
        self.assertIn("Lastet inn i databasen", output)
        self.client.force_login(make_user("it-admin", "IT"))
        self.assertEqual(equipment_rows(self.client), [
            (1001, "Laptop", "I bruk", "Oslo", "erik", "", ""),
            (1002, "Monitor", "I bruk", "Bergen", "anna", "", ""),
            (1003, "Printer", "Tilgjengelig", "Trondheim", "", "", "Gammel ID 1003 brukt på to enheter i gammelt register"),
            (1003, "Laptop", "I bruk", "Oslo", "thomas", "", "Gammel ID 1003 brukt på to enheter i gammelt register"),
            (1006, "Keyboard", "Tilgjengelig", "Oslo", "", "", ""),
            (1008, "Laptop", "Kassert", "Bergen", "", "", "Ansvarlig i gammelt register: Anna"),
            (1009, "Monitor", "I bruk", "Oslo", "erik", "", "Opprinnelig ID -1009"),
            (1010, "Router", "I bruk", "Trondheim", "", "IT", ""),
        ])

    def test_a_second_run_changes_neither_files_nor_database(self):
        self.run_attached()
        first = [(self.clean / name).read_bytes() for name in ("equipment.csv", "rejected-rows.csv")]
        output = self.run_attached()
        self.assertEqual([(self.clean / name).read_bytes() for name in ("equipment.csv", "rejected-rows.csv")], first)
        self.assertIn("Importen er allerede lastet inn", output)
        self.client.force_login(make_user("it-admin", "IT"))
        self.assertEqual(len(equipment_rows(self.client)), 8)

    def test_checked_in_clean_files_are_what_the_command_writes(self):
        self.run_attached()
        for name in ("equipment.csv", "rejected-rows.csv"):
            with self.subTest(name=name):
                self.assertEqual((CHECKED_IN_CLEAN / name).read_bytes(), (self.clean / name).read_bytes())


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


class LoadTests(RuleTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(make_user("it-admin", "IT"))

    def test_new_category_is_created_with_a_capital_and_existing_ones_are_reused(self):
        Category.objects.create(name="Laptop")
        self.run_import(["1,laptop,Oslo,,Available", "2,router,Oslo,IT,Active"])
        response = self.client.get("/admin/inventory/category/")
        self.assertEqual([str(c) for c in response.context["cl"].result_list], ["Laptop", "Router"])
        self.assertEqual(
            [(row[0], row[1]) for row in equipment_rows(self.client)], [(1, "Laptop"), (2, "Router")]
        )

    def test_spellings_of_one_new_category_give_one_category_named_by_the_first(self):
        self.run_import(["1,laptop,Oslo,,Available", "2,LAPTOP,Oslo,,Available"])
        self.assertEqual([row["kategori"] for row in self.equipment()], ["Laptop", "Laptop"])
        response = self.client.get("/admin/inventory/category/")
        self.assertEqual([str(c) for c in response.context["cl"].result_list], ["Laptop"])
        self.assertEqual(
            [(row[0], row[1]) for row in equipment_rows(self.client)], [(1, "Laptop"), (2, "Laptop")]
        )

    def test_imported_records_are_logged_with_actor_import(self):
        self.run_import(["1001,router,Oslo,IT,Active"])
        rows = log_rows(self.client, object_type="utstyr")
        self.assertIn(("import", "opprettet", "Router #1", "gammel ID", "", "1001"), rows)
        self.assertIn(("import", "opprettet", "Router #1", "ansvarlig avdeling", "", "IT"), rows)
        self.assertIn(("import", "opprettet", "Router", "navn", "", "Router"), log_rows(self.client, object_type="kategori"))

    def test_existing_equipment_with_legacy_id_skips_both_the_load_and_the_files(self):
        self.run_import(["1,Laptop,Oslo,,Available"])
        output = self.run_import(["2,Monitor,Oslo,,Available"])
        self.assertIn("Importen er allerede lastet inn", output)
        self.assertEqual([row["gammel_id"] for row in self.equipment()], ["1"])
        self.assertEqual([row[0] for row in equipment_rows(self.client)], [1])

    def test_equipment_without_legacy_id_does_not_block_the_load(self):
        Equipment.objects.create(category=Category.objects.create(name="Laptop"), location=self.oslo)
        output = self.run_import(["1,Laptop,Oslo,,Available"])
        self.assertIn("Lastet inn i databasen", output)
        self.assertEqual([row[0] for row in equipment_rows(self.client)], [None, 1])

    def test_a_failure_while_loading_leaves_nothing_in_the_database_or_the_files(self):
        def fail_on_second(sender, instance, created, **kwargs):
            if instance.legacy_id == 2:
                raise RuntimeError("disk full")

        post_save.connect(fail_on_second, sender=Equipment)
        self.addCleanup(post_save.disconnect, fail_on_second, sender=Equipment)
        with self.assertRaises(RuntimeError):
            self.run_import(["1,Laptop,Oslo,,Available", "2,router,Oslo,,Available"])
        self.assertEqual(equipment_rows(self.client), [])
        self.assertNotContains(self.client.get("/admin/inventory/category/"), "Laptop")
        self.assertFalse(self.clean.exists())


class FormatTests(ImportTestCase):
    def assert_refused_without_writing(self, content, message):
        (self.raw / "equipment-export.csv").write_bytes(content)
        with self.assertRaisesMessage(CommandError, message):
            call_command("import_legacy", stdout=io.StringIO())
        self.assertFalse(self.clean.exists())

    def test_semicolon_separated_export_is_refused(self):
        self.assert_refused_without_writing(
            "ID;Utstyr;Lokasjon;Ansvarlig;Status\n1001;Laptop;Oslo;Erik;Active\n".encode("utf-8"),
            "Eksporten mangler kolonnene ID, Utstyr, Lokasjon, Ansvarlig, Status.",
        )

    def test_export_that_is_not_utf8_is_refused(self):
        self.assert_refused_without_writing(
            (HEADER + "1001,Laptop,Tromsø,Erik,Active\n").encode("cp1252"), "er ikke UTF-8",
        )


class SafeLoadTests(RuleTestCase):
    def test_line_numbers_count_blank_lines_and_values_over_several_lines(self):
        self.run_import(["1001,Laptop,Oslo,Erik,Active", "", '1002,"Lap', 'top",Oslo,Erik,Unknown', "1003,,Oslo,Erik,Active"])
        self.assertEqual(set(self.reasons()), {"4", "6"})

    def test_rows_the_model_refuses_are_rejected_and_the_rest_loaded(self):
        output = self.run_import([
            "1001,Laptop,Oslo,Erik,Active",
            "99999999999999999999,Laptop,Oslo,Erik,Active",
            f"1002,{'X' * 101},Oslo,Erik,Active",
            "0,Laptop,Oslo,Erik,Active",
            "1003,Laptop,Oslo,Erik,Active,ekstra",
        ])
        self.assertIn("1 importert, 4 avvist. Lastet inn i databasen.", output)
        self.assertEqual([row["gammel_id"] for row in self.equipment()], ["1001"])
        self.assertEqual(list(Equipment.objects.values_list("legacy_id", flat=True)), [1001])
        reasons = self.reasons()
        self.assertEqual(set(reasons), {"3", "4", "5", "6"})
        self.assertIn("kategori:", reasons["4"])
        self.assertEqual(reasons["5"], "ugyldig ID '0'")
        self.assertEqual(reasons["6"], "1 verdi(er) for mye")

    def test_a_run_before_the_users_exist_keeps_the_files_true_to_the_database(self):
        self.run_import(["1001,Laptop,Oslo,Anna,Active", "1002,Laptop,Oslo,Erik,Active"])
        make_user("anna", first_name="Anna")
        output = self.run_import(["1001,Laptop,Oslo,Anna,Active", "1002,Laptop,Oslo,Erik,Active"])
        self.assertIn("Importen er allerede lastet inn", output)
        self.assertEqual([row["gammel_id"] for row in self.equipment()], ["1002"])
        self.assertEqual(list(Equipment.objects.values_list("legacy_id", flat=True)), [1002])
        self.assertEqual(self.reasons(), {"2": "ansvarlig 'Anna' gir 0 treff"})
