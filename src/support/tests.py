"""Reporting a problem and following it: the form, the ticket page, and the overview."""
from django.test import TestCase

from accounts.models import Department, Location
from accounts.tests import make_user
from inventory.models import Category, Equipment
from nexus.testing import page_links, page_text
from support.models import Ticket
from support.templatetags.nexus_ui import EQUIPMENT_STATUS, PRIORITY, TICKET_STATUS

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
        text = page_text(response)
        for shown in ["Skjermen er svart", "Kari Nordmann", "Salg", "Bergen", "Henvendelsen er registrert."]:
            with self.subTest(shown=shown):
                self.assertIn(shown, text)
        ticket = response.context["ticket"]
        self.assertEqual((ticket.get_status_display(), ticket.get_priority_display()), ("Ny", "Normal"))
        self.assertRegex(text, r"Status\W+Ny\b")
        self.assertRegex(text, r"Prioritet\W+Normal\b")

    def test_only_the_description_is_required(self):
        response = self.client.post(NEW_URL, {"description": "", "equipment": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["form"].errors), ["description"])
        self.assertIn("Hva er problemet?", page_text(self.client.get(NEW_URL)))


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
        self.assertIn("Her er svaret", page_text(response))
        self.assertEqual(response.context["ticket"].status, Ticket.IN_PROGRESS)
        self.assertRegex(page_text(response), r"Status\W+Under behandling")

    def test_the_page_says_what_happens_next_for_each_status(self):
        for status, words in [(Ticket.NEW, "IT har ikke tatt henvendelsen ennå."),
                              (Ticket.IN_PROGRESS, "IT jobber med saken."),
                              (Ticket.WAITING, "IT trenger svar fra deg."),
                              (Ticket.RESOLVED, "IT har løst henvendelsen.")]:
            with self.subTest(status=status):
                self.set_status(status, "Byttet kabel" if status == Ticket.RESOLVED else "")
                self.assertIn(words, page_text(self.client.get(self.url)))

    def test_an_unassigned_ticket_says_so(self):
        self.assertRegex(page_text(self.client.get(self.url)), r"Behandler\W+Ikke tildelt ennå")

    def test_commenting_and_reopening_are_confirmed(self):
        response = self.client.post(self.url, {"text": "Fortsatt svart"}, follow=True)
        self.assertIn("Kommentaren er sendt.", page_text(response))
        self.set_status(Ticket.RESOLVED, "Byttet kabel")
        response = self.client.post(self.url, {"reopen": "1"}, follow=True)
        self.assertIn("Henvendelsen er gjenåpnet.", page_text(response))
        response = self.client.post(self.url, {"reopen": "1"}, follow=True)
        self.assertNotIn("Henvendelsen er gjenåpnet.", page_text(response))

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
        self.assertNotIn("Gjenåpne", page_text(self.client.get(self.url)))
        self.set_status(Ticket.RESOLVED, "Byttet kabel")
        self.assertIn("Gjenåpne", page_text(self.client.get(self.url)))
        response = self.client.post(self.url, {"reopen": "1"}, follow=True)
        self.assertEqual(response.context["ticket"].status, Ticket.IN_PROGRESS)
        self.assertRegex(page_text(response), r"Status\W+Under behandling")

    def test_a_resolved_ticket_takes_no_comment_until_it_is_reopened(self):
        self.assertIn("Send kommentar", page_text(self.client.get(self.url)))
        self.set_status(Ticket.RESOLVED, "Byttet kabel")
        response = self.client.get(self.url)
        self.assertIsNone(response.context["form"])
        self.assertNotIn("Send kommentar", page_text(response))
        self.assertIn("Gjenåpne den for å skrive en kommentar.", page_text(response))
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
        self.client.post(NEW_URL, {"description": "Printeren virker ikke"})
        resolved = Ticket.objects.get(description="Printeren virker ikke")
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
        links, text = page_links(response), page_text(response)
        self.assertTrue({NEW_URL, open_url, resolved_url} <= links)
        self.assertIn("Meld inn et problem", text)
        self.assertEqual(
            {(t.description, t.status) for t in response.context["my_tickets"]},
            {("Skjermen er svart", Ticket.NEW), ("Printeren virker ikke", Ticket.RESOLVED)},
        )
        self.assertRegex(text, r"Skjermen er svart\W+Ny\b")
        self.assertRegex(text, r"Printeren virker ikke\W+Løst\b")
        self.assertIn("MIN-1", text)
        self.assertEqual([e.serial_number for e in response.context["my_equipment"]], ["MIN-1"])
        self.assertNotContains(response, "Olas problem")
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
        self.assertEqual(response.context["ticket"].equipment, self.mine)
        self.assertIn(str(self.mine), page_text(response))

    def test_someone_elses_equipment_is_refused(self):
        for equipment in [self.others, self.stock]:
            with self.subTest(equipment=equipment.serial_number):
                response = self.client.post(NEW_URL, {"description": "Treg", "equipment": equipment.pk})
                self.assertEqual(response.status_code, 200)
                self.assertIn("equipment", response.context["form"].errors)


class LegendTests(TestCase):
    def test_every_status_and_priority_has_a_legend_entry(self):
        for mapping, choices in [(TICKET_STATUS, Ticket.STATUSES), (PRIORITY, Ticket.PRIORITIES),
                                 (EQUIPMENT_STATUS, Equipment.STATUSES)]:
            with self.subTest(choices=choices):
                self.assertEqual(set(mapping), {value for value, _ in choices})


class MyTicketsOrderTests(ReportTestCase):
    def test_open_tickets_come_first_newest_on_top(self):
        for description, status in [("Eldst åpen", Ticket.NEW), ("Løst", Ticket.RESOLVED), ("Nyest åpen", Ticket.NEW)]:
            Ticket.objects.create(reporter=self.kari, description=description, status=status, resolution="Fikset")
        shown = [t.description for t in self.client.get("/").context["my_tickets"]]
        self.assertEqual(shown, ["Nyest åpen", "Eldst åpen", "Løst"])
