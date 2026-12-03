"""The overview page, logging in, and the demo fixture."""
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.views.defaults import server_error

from accounts.models import Department, Location
from accounts.tests import make_user
from audit.models import AuditEntry
from inventory.models import Category, Equipment
from nexus.testing import page_links, page_text
from support.models import Ticket

User = get_user_model()
FIGURE_TEXT = ["Skjermen er svart", "Under behandling", "Venter på melder", "Bergen", "OLA-1", "Ola Hansen",
               "prioritet", "I drift"]
DEMO_PASSWORD = "nexus-demo"


class OverviewTests(TestCase):
    def test_overview_shows_who_is_logged_in(self):
        self.client.force_login(
            User.objects.create_user(username="kari", first_name="Kari", last_name="Nordmann")
        )
        self.assertIn("Kari Nordmann", page_text(self.client.get("/")))

    def test_only_roles_with_admin_access_see_the_link_to_the_admin(self):
        self.client.force_login(make_user("kari"))
        self.assertNotIn("/admin/", page_links(self.client.get("/")))
        self.client.force_login(make_user("it", "IT"))
        self.assertIn("/admin/", page_links(self.client.get("/")))

    def test_the_side_menu_offers_admin_destinations_only_to_roles_that_work_there(self):
        destinations = {"/admin/support/ticket/", "/admin/inventory/equipment/", "/admin/accounts/user/",
                        "/admin/audit/auditentry/"}
        for role, expected in [
            ("Ansatt", set()),
            ("Ledelse", set()),
            ("Avdelingsleder", destinations - {"/admin/audit/auditentry/"}),
            ("IT", destinations),
        ]:
            with self.subTest(role=role):
                self.client.force_login(make_user(f"menu-{role}", role))
                self.assertEqual(page_links(self.client.get("/")) & destinations, expected)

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
        self.assertIn("/password/", page_links(self.client.get("/")))
        response = self.change("blå-elefant-tårn")
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertIn("Passordet er byttet.", page_text(self.client.get(response.url)))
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
        self.oslo = Location.objects.create(name="Oslo")
        self.bergen = Location.objects.create(name="Bergen")
        kari = make_user("kari", location=self.oslo)
        it = make_user("it", "IT")
        self.unhandled = Ticket.objects.create(reporter=kari, description="Skjermen er svart")
        Ticket.objects.create(reporter=kari, description="Har behandler", handler=it)
        Ticket.objects.create(reporter=kari, description="Jobber med", status=Ticket.IN_PROGRESS)
        Ticket.objects.create(reporter=kari, description="Ferdig", status=Ticket.RESOLVED, resolution="Byttet")
        laptop = Category.objects.create(name="Laptop")
        Equipment.objects.create(category=laptop, location=self.oslo, status="in_use", assigned_to=kari)
        Equipment.objects.create(category=laptop, location=self.oslo, status="in_use", assigned_to=kari)
        Equipment.objects.create(category=laptop, location=self.bergen, status="available")
        ola = make_user("ola", first_name="Ola", last_name="Hansen")
        self.olas = Equipment.objects.create(
            category=laptop, location=self.bergen, status="in_use", assigned_to=ola, serial_number="OLA-1",
        )
        Equipment.objects.create(category=laptop, location=self.bergen, status="retired")
        ola.is_active = False
        ola.save()
        self.viewers = {role: make_user(f"viewer-{role}", role) for role in ["Ansatt", "Avdelingsleder", "IT", "Ledelse"]}
        self.unhandled.priority = Ticket.HIGH
        self.unhandled.save()

    def overview_as(self, role):
        self.client.force_login(self.viewers[role])
        return self.client.get("/")

    def assert_organisation_figures(self, response):
        figures = response.context["organisation"]
        self.assertEqual(
            figures["tickets_per_status"],
            [("new", "Ny", 2), ("in_progress", "Under behandling", 1), ("waiting", "Venter på melder", 0)],
        )
        self.assertEqual(list(figures["unhandled_tickets"]), [self.unhandled])
        self.assertEqual(
            [label for _, label in figures["equipment_statuses"]], ["Tilgjengelig", "I bruk", "Til reparasjon", "Kassert"],
        )
        self.assertEqual(
            figures["equipment_per_location"], [(self.bergen, [1, 1, 0, 1, 2]), (self.oslo, [0, 2, 0, 0, 2])],
        )
        self.assertEqual(figures["equipment_totals"], [1, 3, 0, 1, 4])
        self.assertEqual(list(figures["deactivated_holders_equipment"]), [self.olas])
        text = page_text(response)
        for shown in FIGURE_TEXT:
            with self.subTest(shown=shown):
                self.assertIn(shown, text)
        for read_in_order in [r"\bNy\W+2\b", r"Under behandling\W+1\b", r"Venter på melder\W+0\b",
                              r"Bergen\W+1\W+1\W+0\W+1\W+2\b", r"Oslo\W+0\W+2\W+0\W+0\W+2\b",
                              r"Totalt\W+1\W+3\W+0\W+1\W+4\b", r"Uten behandler\W+1\b"]:
            with self.subTest(read_in_order=read_in_order):
                self.assertRegex(text, read_in_order)
        self.assertNotIn("Har behandler", text)

    def test_it_sees_the_organisation_figures_with_links_to_the_admin(self):
        response = self.overview_as("IT")
        self.assert_organisation_figures(response)
        links = page_links(response)
        for status in ["new", "in_progress", "waiting"]:
            with self.subTest(status=status):
                self.assertIn(f"/admin/support/ticket/?status__exact={status}", links)
        self.assertIn(f"/admin/support/ticket/{self.unhandled.pk}/change/", links)
        self.assertIn(f"/admin/inventory/equipment/{self.olas.pk}/change/", links)

    def test_it_sees_the_latest_events_without_logins_or_password_changes(self):
        viewer = self.viewers["IT"]
        viewer.set_password("nytt-passord-123")
        viewer.save()
        self.client.login(username="viewer-IT", password="feil-passord")
        self.client.login(username="viewer-IT", password="nytt-passord-123")
        response = self.client.get("/")
        events = response.context["organisation"]["latest_events"]
        self.assertEqual(len(events), 6)
        self.assertIn(
            ("endret", f"Henvendelse #{self.unhandled.pk}", ["prioritet: Normal → Høy"]),
            [(e["action"], e["object"], e["details"]) for e in events],
        )
        self.assertFalse([e for e in events if e["action"] in ("innlogging", "mislykket innlogging")])
        self.assertFalse([e for e in events if any(d.startswith("passord") for d in e["details"])])
        for action in [AuditEntry.LOGIN, AuditEntry.LOGIN_FAILED]:
            self.assertTrue(AuditEntry.objects.filter(action=action).exists())

    def test_the_queue_shows_eight_tickets_and_links_to_the_rest(self):
        reporter = self.unhandled.reporter
        for n in range(8):
            Ticket.objects.create(reporter=reporter, description=f"Kø {n}")
        response = self.overview_as("IT")
        self.assertEqual(page_text(response).split().count("Behandle"), 8)
        self.assertIn("Vis alle 9 uten behandler", page_text(response))
        self.assertIn("/admin/support/ticket/?status__exact=new&handler__isnull=True", page_links(response))
        self.assertIn("Viser 8 av 9 uten behandler.", page_text(self.overview_as("Ledelse")))

    def test_a_burst_of_creations_by_one_actor_is_one_event(self):
        for name in ["Mus", "Skjerm", "Tastatur"]:
            Category.objects.create(name=name)
        event = self.overview_as("IT").context["organisation"]["latest_events"][0]
        self.assertEqual((event["action"], event["object"]), ("opprettet", "3 kategorier"))
        self.assertEqual(set(event["details"][0].split(", ")), {"Mus", "Skjerm", "Tastatur"})

    def test_a_ticket_event_links_to_the_ticket_for_it_only(self):
        self.unhandled.priority = Ticket.LOW
        self.unhandled.save()
        url = f"/admin/support/ticket/{self.unhandled.pk}/change/"
        self.assertEqual(self.overview_as("IT").context["organisation"]["latest_events"][0]["url"], url)
        self.assertIn(url, page_links(self.overview_as("IT")))
        self.assertNotIn(url, page_links(self.overview_as("Ledelse")))

    def test_one_save_is_one_event_listing_every_changed_field(self):
        ticket = Ticket.objects.create(reporter=self.viewers["Ansatt"], description="Treg maskin")
        ticket.status, ticket.priority = Ticket.IN_PROGRESS, Ticket.LOW
        ticket.save()
        events = self.overview_as("IT").context["organisation"]["latest_events"]
        self.assertEqual(
            (events[0]["action"], events[0]["object"], events[0]["details"]),
            ("endret", str(ticket), ["status: Ny → Under behandling", "prioritet: Normal → Lav"]),
        )

    def test_creating_a_user_is_one_event(self):
        make_user("per")
        events = self.overview_as("IT").context["organisation"]["latest_events"]
        self.assertEqual([(e["action"], e["object"]) for e in events].count(("opprettet", "per")), 1)

    def test_a_bulk_event_cut_by_the_row_cap_says_at_least(self):
        AuditEntry.objects.bulk_create([
            AuditEntry(action=AuditEntry.CREATED, actor_label="import", object_type="kategori",
                       object_id=str(n), object_repr=f"Kategori {n}")
            for n in range(400)
        ])
        event = self.overview_as("IT").context["organisation"]["latest_events"][0]
        self.assertTrue(event["object"].startswith("minst "), event["object"])

    def test_management_sees_the_same_figures_without_action_links(self):
        response = self.overview_as("Ledelse")
        self.assert_organisation_figures(response)
        self.assertEqual(len(response.context["organisation"]["latest_events"]), 6)
        self.assertNotContains(response, "/admin/support/")
        self.assertNotContains(response, "/admin/inventory/")

    def test_employees_and_department_managers_do_not_see_the_organisation_figures(self):
        for role in ["Ansatt", "Avdelingsleder"]:
            with self.subTest(role=role):
                response = self.overview_as(role)
                self.assertNotIn("organisation", response.context)
                text = page_text(response)
                for hidden in FIGURE_TEXT:
                    self.assertNotIn(hidden, text)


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
                self.assertIn(name, page_text(self.client.get("/")))
                user = User.objects.get(username=username)
                self.assertIn(role, user.groups.values_list("name", flat=True))
                self.assertEqual(user.department.name, department)
                self.client.logout()


class ErrorPageTests(TestCase):
    def test_a_missing_page_is_explained_in_norwegian_inside_the_frame(self):
        self.client.force_login(make_user("kari", first_name="Kari", last_name="Nordmann"))
        response = self.client.get("/tickets/99999/")
        self.assertEqual(response.status_code, 404)
        text = page_text(response)
        for shown in ["Vi finner ikke denne siden", "Til oversikten", "Kari Nordmann"]:
            with self.subTest(shown=shown):
                self.assertIn(shown, text)
        self.assertIn("/", page_links(response))

    def test_a_visitor_who_is_not_logged_in_gets_the_page_without_the_menu(self):
        response = self.client.get("/finnes-ikke/")
        self.assertEqual(response.status_code, 404)
        self.assertIn("Vi finner ikke denne siden", page_text(response))
        self.assertNotIn("Logg ut", page_text(response))

    def test_a_refused_role_is_told_in_norwegian(self):
        self.client.force_login(make_user("kari"))
        response = self.client.get("/admin/", follow=True)
        self.assertEqual(response.status_code, 403)
        self.assertIn("Du har ikke tilgang til denne siden", page_text(response))

    def test_a_server_error_has_a_norwegian_page_that_needs_no_context(self):
        response = server_error(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 500)
        self.assertIn("Noe gikk galt hos oss", page_text(response))
