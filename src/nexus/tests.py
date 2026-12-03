"""The overview page, logging in, and the demo fixture."""
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import Department, Location
from accounts.tests import make_user
from audit.models import AuditEntry
from inventory.models import Category, Equipment
from support.models import Ticket

User = get_user_model()
DEMO_PASSWORD = "nexus-demo"


class OverviewTests(TestCase):
    def test_overview_shows_who_is_logged_in(self):
        self.client.force_login(
            User.objects.create_user(username="kari", first_name="Kari", last_name="Nordmann")
        )
        self.assertContains(self.client.get("/"), "Innlogget som Kari Nordmann")

    def test_only_roles_with_admin_access_see_the_link_to_the_admin(self):
        self.client.force_login(make_user("kari"))
        self.assertNotContains(self.client.get("/"), 'href="/admin/"')
        self.client.force_login(make_user("it", "IT"))
        self.assertContains(self.client.get("/"), '<a href="/admin/">Administrasjon</a>')

    def test_logging_in_lands_on_the_overview(self):
        User.objects.create_user(username="kari", password="hemmelig-123")
        response = self.client.post("/login/", {"username": "kari", "password": "hemmelig-123"})
        self.assertRedirects(response, "/")


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.kari = User.objects.create_user(username="kari", password="startpassord-123")
        self.client.force_login(self.kari)

    def change(self, new_password):
        return self.client.post("/password/", {
            "old_password": "startpassord-123", "new_password1": new_password, "new_password2": new_password,
        })

    def test_an_employee_changes_their_own_password_from_the_overview(self):
        self.assertContains(self.client.get("/"), '<a href="/password/">Bytt passord</a>', html=True)
        self.assertRedirects(self.change("blå-elefant-tårn"), "/password/done/")
        self.kari.refresh_from_db()
        self.assertTrue(self.kari.check_password("blå-elefant-tårn"))

    def test_weak_passwords_are_refused(self):
        for weak in ["1", "password", "12345678901", "kari"]:
            with self.subTest(weak=weak):
                self.assertEqual(self.change(weak).status_code, 200)
                self.kari.refresh_from_db()
                self.assertTrue(self.kari.check_password("startpassord-123"))


class OrganisationOverviewTests(TestCase):
    def setUp(self):
        oslo = Location.objects.create(name="Oslo")
        bergen = Location.objects.create(name="Bergen")
        kari = make_user("kari", location=oslo)
        it = make_user("it", "IT")
        self.unhandled = Ticket.objects.create(reporter=kari, description="Skjermen er svart")
        Ticket.objects.create(reporter=kari, description="Har behandler", handler=it)
        Ticket.objects.create(reporter=kari, description="Jobber med", status=Ticket.IN_PROGRESS)
        Ticket.objects.create(reporter=kari, description="Ferdig", status=Ticket.RESOLVED, resolution="Byttet")
        laptop = Category.objects.create(name="Laptop")
        Equipment.objects.create(category=laptop, location=oslo, status="in_use", assigned_to=kari)
        Equipment.objects.create(category=laptop, location=oslo, status="in_use", assigned_to=kari)
        Equipment.objects.create(category=laptop, location=bergen, status="available")
        ola = make_user("ola", first_name="Ola", last_name="Hansen")
        self.olas = Equipment.objects.create(
            category=laptop, location=bergen, status="in_use", assigned_to=ola, serial_number="OLA-1",
        )
        ola.is_active = False
        ola.save()
        self.viewers = {role: make_user(f"viewer-{role}", role) for role in ["Ansatt", "Avdelingsleder", "IT", "Ledelse"]}
        self.unhandled.priority = Ticket.HIGH
        self.unhandled.save()

    def overview_as(self, role):
        self.client.force_login(self.viewers[role])
        return self.client.get("/")

    def test_it_sees_open_tickets_per_status_with_links(self):
        response = self.overview_as("IT")
        for status, label, count in [("new", "Ny", 2), ("in_progress", "Under behandling", 1),
                                     ("waiting", "Venter på melder", 0)]:
            with self.subTest(status=status):
                self.assertContains(
                    response,
                    f'<tr><th><a href="/admin/support/ticket/?status__exact={status}">{label}</a></th>'
                    f"<td>{count}</td></tr>",
                    html=True,
                )

    def test_it_sees_new_tickets_without_handler_with_links(self):
        response = self.overview_as("IT")
        self.assertContains(
            response,
            f'<li><a href="/admin/support/ticket/{self.unhandled.pk}/change/">'
            f"Henvendelse #{self.unhandled.pk}: Skjermen er svart</a></li>",
            html=True,
        )
        self.assertNotContains(response, "Har behandler")

    def test_it_sees_equipment_per_status_and_location(self):
        response = self.overview_as("IT")
        self.assertContains(
            response,
            "<tr><th>Lokasjon</th><th>Tilgjengelig</th><th>I bruk</th><th>Til reparasjon</th>"
            "<th>Kassert</th></tr>",
            html=True,
        )
        self.assertContains(response, "<tr><th>Bergen</th><td>1</td><td>1</td><td>0</td><td>0</td></tr>", html=True)
        self.assertContains(response, "<tr><th>Oslo</th><td>0</td><td>2</td><td>0</td><td>0</td></tr>", html=True)

    def test_it_sees_equipment_held_by_deactivated_users_with_links(self):
        response = self.overview_as("IT")
        self.assertContains(
            response,
            f'<li><a href="/admin/inventory/equipment/{self.olas.pk}/change/">'
            f"Laptop #{self.olas.pk} (OLA-1)</a> hos Ola Hansen</li>",
            html=True,
        )

    def test_it_sees_the_ten_latest_changes(self):
        response = self.overview_as("IT")
        self.assertContains(response, '<tr class="change">', count=10)
        self.assertContains(
            response,
            f"<td>endret</td><td>Henvendelse #{self.unhandled.pk}</td><td>prioritet</td><td>Normal</td><td>Høy</td>",
        )
        self.assertContains(response, "<td>innlogging</td><td>viewer-IT</td>")

    def test_management_sees_the_same_figures_without_action_links(self):
        response = self.overview_as("Ledelse")
        for fragment in [
            "<tr><th>Ny</th><td>2</td></tr>",
            "<tr><th>Under behandling</th><td>1</td></tr>",
            "<tr><th>Venter på melder</th><td>0</td></tr>",
            f"<li>Henvendelse #{self.unhandled.pk}: Skjermen er svart</li>",
            "<tr><th>Oslo</th><td>0</td><td>2</td><td>0</td><td>0</td></tr>",
            f"<li>Laptop #{self.olas.pk} (OLA-1) hos Ola Hansen</li>",
        ]:
            with self.subTest(fragment=fragment):
                self.assertContains(response, fragment, html=True)
        self.assertContains(response, '<tr class="change">', count=10)
        self.assertNotContains(response, "/admin/support/")
        self.assertNotContains(response, "/admin/inventory/")

    def test_employees_and_department_managers_do_not_see_the_organisation_figures(self):
        for role in ["Ansatt", "Avdelingsleder"]:
            response = self.overview_as(role)
            for heading in ["Åpne henvendelser per status", "Nye henvendelser uten behandler",
                            "Utstyr per status og lokasjon", "Utstyr hos deaktiverte brukere",
                            "De ti siste endringene"]:
                with self.subTest(role=role, heading=heading):
                    self.assertNotContains(response, heading)
            self.assertNotContains(response, "Skjermen er svart")
            self.assertNotContains(response, "OLA-1")


class DemoFixtureTests(TestCase):
    fixtures = ["demo"]

    def test_locations_and_departments(self):
        self.assertEqual(
            set(Location.objects.values_list("name", flat=True)), {"Oslo", "Bergen", "Trondheim"}
        )
        self.assertEqual(
            set(Department.objects.values_list("name", flat=True)),
            {"IT", "Økonomi", "Salg", "Drift"},
        )

    def test_exactly_one_erik_anna_thomas_and_maria(self):
        for name in ["Erik", "Anna", "Thomas", "Maria"]:
            with self.subTest(name=name):
                self.assertEqual(User.objects.filter(first_name=name, is_active=True).count(), 1)

    def test_one_user_per_role_logs_in_with_the_readme_password(self):
        readme = (settings.REPO_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn(DEMO_PASSWORD, readme)
        staff_roles = ["Avdelingsleder", "IT", "Ledelse"]
        users = {role: User.objects.get(groups__name=role) for role in staff_roles}
        users["Ansatt"] = User.objects.exclude(groups__name__in=staff_roles).first()
        for role, admin_status in [("Ansatt", 403), ("Avdelingsleder", 200), ("IT", 200), ("Ledelse", 200)]:
            with self.subTest(role=role):
                user = users[role]
                self.assertIsNotNone(user)
                self.assertTrue(self.client.login(username=user.username, password=DEMO_PASSWORD))
                self.assertEqual(self.client.get("/admin/", follow=True).status_code, admin_status)
                self.client.logout()

    def test_logging_in_as_a_demo_user_changes_nothing_in_the_log(self):
        for user in User.objects.all():
            with self.subTest(username=user.username):
                self.assertTrue(self.client.login(username=user.username, password=DEMO_PASSWORD))
                self.client.logout()
        self.assertFalse(AuditEntry.objects.filter(action=AuditEntry.CHANGED).exists())

    def test_every_user_in_the_readme_table_logs_in_with_the_listed_name_role_and_department(self):
        readme = (settings.REPO_DIR / "README.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `(\w+)` \| (.+?) \| (.+?) \| (.+?) \|$", readme, re.MULTILINE)
        self.assertEqual(len(rows), 4)
        for username, name, role, department in rows:
            with self.subTest(username=username):
                self.assertTrue(self.client.login(username=username, password=DEMO_PASSWORD))
                self.assertContains(self.client.get("/"), f"Innlogget som {name}")
                user = User.objects.get(username=username)
                self.assertIn(role, user.groups.values_list("name", flat=True))
                self.assertEqual(user.department.name, department)
                self.client.logout()
