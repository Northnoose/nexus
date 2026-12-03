"""Equipment in the admin as IT and Ledelse use it: registering, the status rules, search and filters, no deletion, and the history."""
from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import Department, Location
from accounts.tests import make_user
from inventory.models import Category, Equipment
from nexus.testing import page_text

LIST_URL = "/admin/inventory/equipment/"
ADD_URL = f"{LIST_URL}add/"
CATEGORY_URL = "/admin/inventory/category/"


class EquipmentTestCase(TestCase):
    def setUp(self):
        self.laptop = Category.objects.create(name="Laptop")
        self.oslo = Location.objects.create(name="Oslo")
        self.it_dept = Department.objects.create(name="IT")
        self.it = make_user("it", "IT")
        self.client.force_login(self.it)

    def form(self, **changes):
        """The admin form data for a laptop in Oslo on stock, with the given changes."""
        return {
            "category": self.laptop.pk, "location": self.oslo.pk, "status": "available",
            "assigned_to": "", "responsible_department": "", "serial_number": "",
            "note": "", "legacy_id": "", **changes,
        }

    def errors(self, response):
        """The form errors the admin shows, as one list of messages."""
        form = response.context["adminform"].form
        return [message for messages in form.errors.values() for message in messages]


class RegisterTests(EquipmentTestCase):
    def test_it_registers_equipment_with_all_fields(self):
        response = self.client.post(ADD_URL, self.form(
            status="in_use", assigned_to=self.it.pk, responsible_department=self.it_dept.pk,
            serial_number="SN-1", note="Ny", legacy_id="1001",
        ))
        self.assertEqual(response.status_code, 302)
        page = self.client.get(LIST_URL, {"q": "SN-1"})
        self.assertContains(page, "SN-1")
        self.assertContains(page, "I bruk")

    def test_it_extends_the_category_list(self):
        self.assertEqual(self.client.post(f"{CATEGORY_URL}add/", {"name": "Monitor"}).status_code, 302)
        self.assertContains(self.client.get(ADD_URL), "Monitor")


class StatusRuleTests(EquipmentTestCase):
    def test_available_and_retired_cannot_be_assigned(self):
        for status, message in [
            ("available", "Tilgjengelig utstyr kan ikke være tildelt noen."),
            ("retired", "Kassert utstyr kan ikke være tildelt noen."),
        ]:
            with self.subTest(status=status):
                response = self.client.post(ADD_URL, self.form(status=status, assigned_to=self.it.pk))
                self.assertEqual(response.status_code, 200)
                self.assertIn(message, self.errors(response))

    def test_available_and_retired_without_assignee_are_accepted(self):
        for status in ["available", "retired"]:
            with self.subTest(status=status):
                self.assertEqual(self.client.post(ADD_URL, self.form(status=status)).status_code, 302)

    def test_in_use_needs_a_person_or_a_responsible_department(self):
        response = self.client.post(ADD_URL, self.form(status="in_use"))
        self.assertIn(
            "Utstyr i bruk må ha en tildelt person eller en ansvarlig avdeling.", self.errors(response)
        )
        for holder in [{"assigned_to": self.it.pk}, {"responsible_department": self.it_dept.pk}]:
            with self.subTest(holder=holder):
                self.assertEqual(
                    self.client.post(ADD_URL, self.form(status="in_use", **holder)).status_code, 302
                )

    def test_retired_is_final(self):
        self.client.post(ADD_URL, self.form(status="retired", serial_number="SN-K"))
        url = f"{LIST_URL}{Equipment.objects.get(serial_number='SN-K').pk}/change/"
        for changes, message in [
            ({"status": "available"}, "Kassert utstyr kan ikke få en annen status."),
            ({"status": "in_use", "assigned_to": self.it.pk}, "Kassert utstyr kan ikke få en annen status."),
            ({"assigned_to": self.it.pk}, "Kassert utstyr kan ikke være tildelt noen."),
        ]:
            with self.subTest(changes=changes):
                response = self.client.post(url, self.form(**{"status": "retired", "serial_number": "SN-K", **changes}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(message, self.errors(response))
        self.assertEqual(self.client.post(url, self.form(status="retired", serial_number="SN-K", note="Knust")).status_code, 302)


class SearchAndFilterTests(EquipmentTestCase):
    def setUp(self):
        super().setUp()
        self.bergen = Location.objects.create(name="Bergen")
        self.monitor = Category.objects.create(name="Monitor")
        sales = Department.objects.create(name="Salg")
        kari = make_user("kari", first_name="Kari", last_name="Nordmann", department=sales)
        for serial, fields in [
            ("SN-A", {"status": "available", "legacy_id": 1001, "note": "Ripe i skjermen"}),
            ("SN-B", {"status": "in_use", "assigned_to": kari, "category": self.monitor}),
            ("SN-C", {"status": "in_use", "responsible_department": sales, "location": self.bergen}),
            ("SN-D", {"status": "in_repair", "responsible_department": self.it_dept}),
            ("SN-K", {"status": "retired", "legacy_id": 1002, "note": "Ripe"}),
        ]:
            Equipment.objects.create(**{"category": self.laptop, "location": self.oslo, "serial_number": serial, **fields})
        self.ids = {e.serial_number: e.pk for e in Equipment.objects.all()}
        self.ids.update(oslo=self.oslo.pk, bergen=self.bergen.pk, monitor=self.monitor.pk, salg=sales.pk)

    def listed(self, **params):
        """The serial numbers the equipment list shows for the given query parameters."""
        response = self.client.get(LIST_URL, params)
        self.assertEqual(response.status_code, 200)
        return {e.serial_number for e in response.context["cl"].result_list}

    def test_search_on_serial_number_legacy_id_assigned_person_and_note(self):
        for term, expected in [
            ("SN-C", {"SN-C"}),
            ("1001", {"SN-A"}),
            ("kari", {"SN-B"}),
            ("Nordmann", {"SN-B"}),
            ("skjermen", {"SN-A"}),
        ]:
            with self.subTest(term=term):
                self.assertEqual(self.listed(q=term), expected)

    def test_filter_on_category_status_location_and_department(self):
        for params, expected in [
            ({"category__id__exact": self.ids["monitor"]}, {"SN-B"}),
            ({"status": "in_use"}, {"SN-B", "SN-C"}),
            ({"location__id__exact": self.ids["bergen"]}, {"SN-C"}),
            ({"department": self.ids["salg"]}, {"SN-B", "SN-C"}),
        ]:
            with self.subTest(params=params):
                self.assertEqual(self.listed(**params), expected)

    def test_retired_is_hidden_by_default_and_shown_with_a_filter(self):
        self.assertEqual(self.listed(), {"SN-A", "SN-B", "SN-C", "SN-D"})
        self.assertEqual(self.listed(q="Ripe"), {"SN-A"})
        self.assertEqual(self.listed(status="retired"), {"SN-K"})
        self.assertEqual(self.listed(status="all"), {"SN-A", "SN-B", "SN-C", "SN-D", "SN-K"})
        self.assertContains(self.client.get(LIST_URL), "Alle, også kassert")


class NoDeletionTests(EquipmentTestCase):
    def test_nobody_can_delete_equipment_or_categories(self):
        equipment = Equipment.objects.create(category=self.laptop, location=self.oslo)
        root = get_user_model().objects.create_superuser(username="root", password="x")
        for user in [self.it, root]:
            self.client.force_login(user)
            for list_url, obj in [(LIST_URL, equipment), (CATEGORY_URL, self.laptop)]:
                with self.subTest(user=user.username, url=list_url):
                    url = f"{list_url}{obj.pk}/delete/"
                    self.assertEqual(self.client.get(url).status_code, 403)
                    self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
                    self.client.post(list_url, {
                        "action": "delete_selected", "_selected_action": [obj.pk], "post": "yes",
                    })
                    self.assertEqual(self.client.get(f"{list_url}{obj.pk}/change/").status_code, 200)


class ManagementReadOnlyTests(EquipmentTestCase):
    def test_ledelse_reads_equipment_and_categories_but_cannot_change_them(self):
        equipment = Equipment.objects.create(category=self.laptop, location=self.oslo, serial_number="SN-L")
        self.client.force_login(make_user("ledelse", "Ledelse"))
        for list_url, obj in [(LIST_URL, equipment), (CATEGORY_URL, self.laptop)]:
            with self.subTest(url=list_url):
                change_url = f"{list_url}{obj.pk}/change/"
                self.assertEqual(self.client.get(list_url).status_code, 200)
                page = self.client.get(change_url)
                self.assertEqual(page.status_code, 200)
                self.assertNotContains(page, 'name="_save"')
                self.assertEqual(self.client.get(f"{list_url}add/").status_code, 403)
                self.assertEqual(self.client.post(change_url, self.form(note="Endret", name="Endret")).status_code, 403)
        equipment.refresh_from_db()
        self.laptop.refresh_from_db()
        self.assertEqual((equipment.note, self.laptop.name), ("", "Laptop"))


class HistoryTests(EquipmentTestCase):
    def test_equipment_page_shows_its_log_entries_as_history(self):
        kari = make_user("kari")
        self.client.post(ADD_URL, self.form(serial_number="SN-H"))
        url = f"{LIST_URL}{Equipment.objects.get(serial_number='SN-H').pk}/change/"
        self.client.post(url, self.form(serial_number="SN-H", status="in_use", assigned_to=kari.pk))
        self.client.post(url, self.form(serial_number="SN-H", status="retired"))
        Equipment.objects.create(category=self.laptop, location=self.oslo, serial_number="SN-ANNEN")
        self.client.force_login(make_user("ledelse", "Ledelse"))
        history = [
            (e.performed_by, e.get_action_display(), e.field, e.old_value, e.new_value)
            for e in self.client.get(url).context["history"]
        ]
        self.assertCountEqual(history[:4], [
            ("it", "endret", "status", "I bruk", "Kassert"),
            ("it", "endret", "tildelt", "kari", ""),
            ("it", "endret", "status", "Tilgjengelig", "I bruk"),
            ("it", "endret", "tildelt", "", "kari"),
        ])
        self.assertIn(("it", "opprettet", "serienummer", "", "SN-H"), history)
        self.assertNotIn(("system", "opprettet", "serienummer", "", "SN-ANNEN"), history)
        page = self.client.get(url)
        self.assertContains(page, "Historikk")
        self.assertContains(page, "Kassert")


class ListLookTests(EquipmentTestCase):
    def filter_titles(self):
        return [spec.title for spec in self.client.get(LIST_URL).context["cl"].filter_specs]

    def test_the_department_filter_is_left_out_for_avdelingsleder(self):
        self.assertIn("avdeling", self.filter_titles())
        self.client.force_login(make_user("leder", "Avdelingsleder", department=self.it_dept))
        self.assertNotIn("avdeling", self.filter_titles())

    def test_the_list_shows_status_with_the_legend_and_the_holder_by_name(self):
        holder = make_user("ola", first_name="Ola", last_name="Hansen")
        Equipment.objects.create(category=self.laptop, location=self.oslo, status="in_use", assigned_to=holder)
        page = self.client.get(LIST_URL)
        self.assertContains(page, 'href="#q-inuse"')
        self.assertIn("Ola Hansen", page_text(page))
        self.assertNotIn("Gammel ID", page_text(page))
