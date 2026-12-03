"""Reporting a problem and following it: the form, the ticket page, and the overview."""
from django.test import TestCase

from accounts.models import Department, Location
from accounts.tests import make_user
from inventory.models import Category, Equipment
from support.models import Ticket

NEW_URL = "/tickets/new/"


class ReportTestCase(TestCase):
    def setUp(self):
        self.salg = Department.objects.create(name="Salg")
        self.bergen = Location.objects.create(name="Bergen")
        self.kari = make_user(
            "kari", first_name="Kari", last_name="Nordmann", department=self.salg, location=self.bergen,
        )
        self.client.force_login(self.kari)


class ReportTests(ReportTestCase):
    def test_submitting_lands_on_the_ticket_page_with_the_filled_in_fields(self):
        response = self.client.post(NEW_URL, {"description": "Skjermen er svart"}, follow=True)
        self.assertEqual(response.redirect_chain[-1][1], 302)
        self.assertRegex(response.redirect_chain[-1][0], r"^/tickets/\d+/$")
        for text in ["Skjermen er svart", "Kari Nordmann", "Salg", "Bergen", "Henvendelsen er registrert."]:
            self.assertContains(response, text)
        self.assertContains(response, "<dd>Ny</dd>", html=True)
        self.assertContains(response, "<dd>Normal</dd>", html=True)

    def test_only_the_description_is_required(self):
        response = self.client.post(NEW_URL, {"description": "", "equipment": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["form"].errors), ["description"])
        self.assertContains(self.client.get(NEW_URL), "Hva er problemet?")


class TicketPageTests(ReportTestCase):
    def test_only_the_reporter_opens_the_ticket_page(self):
        url = self.client.post(NEW_URL, {"description": "Skjermen er svart"}).url
        self.assertEqual(self.client.get(url).status_code, 200)
        for user in [make_user("ola"), make_user("it", "IT"), make_user("leder", "Ledelse")]:
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertRedirects(self.client.get(url), f"/login/?next={url}")


class ReporterStatusTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.url = self.client.post(NEW_URL, {"description": "Skjermen er svart"}).url
        self.ticket = Ticket.objects.get()

    def set_status(self, status, resolution=""):
        self.ticket.status, self.ticket.resolution = status, resolution
        self.ticket.save()

    def status_shown(self):
        return self.client.get(self.url).context["ticket"].get_status_display()

    def test_a_comment_on_a_ticket_waiting_for_the_reporter_moves_it_to_under_behandling(self):
        self.set_status(Ticket.WAITING)
        response = self.client.post(self.url, {"text": "Her er svaret"}, follow=True)
        self.assertContains(response, "Her er svaret")
        self.assertContains(response, "<dd>Under behandling</dd>", html=True)

    def test_a_comment_leaves_other_statuses_alone(self):
        for status in [Ticket.NEW, Ticket.IN_PROGRESS]:
            with self.subTest(status=status):
                self.set_status(status)
                self.client.post(self.url, {"text": "Noe mer"})
                self.assertEqual(self.client.get(self.url).context["ticket"].status, status)

    def test_an_empty_comment_is_refused(self):
        response = self.client.post(self.url, {"text": " "})
        self.assertEqual(response.status_code, 200)
        self.assertIn("text", response.context["form"].errors)

    def test_the_reporter_reopens_a_resolved_ticket(self):
        self.assertNotContains(self.client.get(self.url), "Gjenåpne")
        self.set_status(Ticket.RESOLVED, "Byttet kabel")
        self.assertContains(self.client.get(self.url), "Gjenåpne")
        response = self.client.post(self.url, {"reopen": "1"}, follow=True)
        self.assertContains(response, "<dd>Under behandling</dd>", html=True)

    def test_a_resolved_ticket_takes_no_comment_until_it_is_reopened(self):
        self.set_status(Ticket.RESOLVED, "Byttet kabel")
        response = self.client.get(self.url)
        self.assertNotContains(response, "Send kommentar")
        self.assertContains(response, "Gjenåpne den for å skrive en kommentar.")
        self.client.post(self.url, {"text": "Det virker ikke likevel"})
        self.assertFalse(self.ticket.comments.exists())
        self.assertEqual(self.client.get(self.url).context["ticket"].status, Ticket.RESOLVED)

    def test_the_reporter_cannot_change_the_status_in_other_ways(self):
        for status in [Ticket.NEW, Ticket.IN_PROGRESS, Ticket.WAITING]:
            with self.subTest(status=status):
                self.set_status(status)
                self.client.post(self.url, {"reopen": "1"})
                self.client.post(self.url, {"status": Ticket.RESOLVED, "resolution": "Fikset selv", "text": "x"})
                self.assertEqual(
                    self.client.get(self.url).context["ticket"].status,
                    Ticket.IN_PROGRESS if status == Ticket.WAITING else status,
                )

    def test_another_user_cannot_comment_or_reopen(self):
        self.set_status(Ticket.RESOLVED, "Byttet kabel")
        self.client.force_login(make_user("ola"))
        for data in [{"text": "Hei"}, {"reopen": "1"}]:
            with self.subTest(data=data):
                self.assertEqual(self.client.post(self.url, data).status_code, 404)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.RESOLVED)


class OverviewTests(ReportTestCase):
    def test_overview_shows_the_report_button_all_my_tickets_and_my_equipment(self):
        open_url = self.client.post(NEW_URL, {"description": "Skjermen er svart"}).url
        self.client.post(NEW_URL, {"description": "Løst problem"})
        resolved = Ticket.objects.get(description="Løst problem")
        resolved.status, resolved.resolution = Ticket.RESOLVED, "Byttet kabel"
        resolved.save()
        resolved_url = f"/tickets/{resolved.pk}/"
        ola = make_user("ola")
        Ticket.objects.create(reporter=ola, description="Olas problem")
        laptop = Category.objects.create(name="Laptop")
        Equipment.objects.create(category=laptop, location=self.bergen, status="in_use",
                                 assigned_to=self.kari, serial_number="MIN-1")
        Equipment.objects.create(category=laptop, location=self.bergen, status="in_use",
                                 assigned_to=ola, serial_number="OLA-1")

        response = self.client.get("/")
        self.assertContains(response, f'<a href="{NEW_URL}">Meld inn et problem</a>', html=True)
        self.assertContains(response, "Skjermen er svart")
        self.assertContains(response, f'href="{open_url}"')
        self.assertContains(response, f'href="{resolved_url}"')
        self.assertContains(response, "Løst problem</a> – Løst")
        self.assertNotContains(response, "Olas problem")
        self.assertContains(response, "MIN-1")
        self.assertNotContains(response, "OLA-1")


class EquipmentChoiceTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        laptop = Category.objects.create(name="Laptop")
        owner = {"category": laptop, "location": self.bergen}
        self.mine = Equipment.objects.create(**owner, status="in_use", assigned_to=self.kari, serial_number="MIN-1")
        self.repair = Equipment.objects.create(**owner, status="in_repair", assigned_to=self.kari, serial_number="MIN-2")
        Equipment.objects.create(**owner, status="retired", assigned_to=self.kari, serial_number="KAS-1")
        self.others = Equipment.objects.create(
            **owner, status="in_use", assigned_to=make_user("ola"), serial_number="OLA-1",
        )
        self.stock = Equipment.objects.create(**owner, serial_number="LAGER-1")

    def test_the_form_offers_only_my_equipment_that_is_not_retired(self):
        choices = {str(e) for e in self.client.get(NEW_URL).context["form"].fields["equipment"].queryset}
        self.assertEqual(choices, {str(self.mine), str(self.repair)})

    def test_my_equipment_is_shown_on_the_ticket(self):
        response = self.client.post(NEW_URL, {"description": "Treg", "equipment": self.mine.pk}, follow=True)
        self.assertContains(response, f"<dd>{self.mine}</dd>", html=True)

    def test_someone_elses_equipment_is_refused(self):
        for equipment in [self.others, self.stock]:
            with self.subTest(equipment=equipment.serial_number):
                response = self.client.post(NEW_URL, {"description": "Treg", "equipment": equipment.pk})
                self.assertEqual(response.status_code, 200)
                self.assertIn("equipment", response.context["form"].errors)
