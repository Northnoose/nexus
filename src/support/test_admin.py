"""Handling tickets in the admin as IT and Ledelse use it: the list, the fields IT sets, the status rules, comments, and no deletion (ADR 0016, 0018)."""
import re

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from accounts.models import Department, Location
from accounts.tests import make_user
from audit.models import AuditEntry
from inventory.models import Category, Equipment
from nexus.testing import page_text
from support.models import Ticket

LIST_URL = "/admin/support/ticket/"


def change_url(ticket):
    return f"{LIST_URL}{ticket.pk}/change/"


class TicketAdminTestCase(TestCase):
    def setUp(self):
        self.salg = Department.objects.create(name="Salg")
        self.drift = Department.objects.create(name="Drift")
        self.oslo = Location.objects.create(name="Oslo")
        self.bergen = Location.objects.create(name="Bergen")
        self.kari = make_user("kari", first_name="Kari", last_name="Nordmann",
                              department=self.salg, location=self.bergen)
        self.ola = make_user("ola", department=self.drift, location=self.oslo)
        self.it = make_user("it", "IT", first_name="Ivar", last_name="Tangen")
        self.ticket = Ticket.objects.create(reporter=self.kari, description="Skjermen er svart")
        self.client.force_login(self.it)

    def form(self, ticket=None, **changes):
        """The admin form data for the ticket as it is stored, with the given changes and no new comment."""
        ticket = ticket or self.ticket
        return {
            "status": ticket.status, "priority": ticket.priority,
            "handler": ticket.handler_id or "", "equipment": ticket.equipment_id or "",
            "resolution": ticket.resolution,
            "comments-TOTAL_FORMS": "1", "comments-INITIAL_FORMS": "0",
            "comments-MIN_NUM_FORMS": "0", "comments-MAX_NUM_FORMS": "1000",
            "comments-0-text": "",
            **changes,
        }

    def errors(self, response):
        """The form errors the admin shows, as one list of messages."""
        form = response.context["adminform"].form
        return [message for messages in form.errors.values() for message in messages]


class ListTests(TicketAdminTestCase):
    def setUp(self):
        super().setUp()
        self.olas = Ticket.objects.create(reporter=self.ola, description="Skriveren virker ikke")
        self.olas.status, self.olas.priority, self.olas.handler = Ticket.IN_PROGRESS, Ticket.HIGH, self.it
        self.olas.save()

    def listed(self, **params):
        """The descriptions the ticket list shows for the given query parameters."""
        response = self.client.get(LIST_URL, params)
        self.assertEqual(response.status_code, 200)
        return {t.description for t in response.context["cl"].result_list}

    def test_it_sees_all_tickets(self):
        self.assertEqual(self.listed(), {"Skjermen er svart", "Skriveren virker ikke"})

    def test_search_on_description_and_reporter(self):
        for term, expected in [("skriveren", {"Skriveren virker ikke"}), ("Nordmann", {"Skjermen er svart"})]:
            with self.subTest(term=term):
                self.assertEqual(self.listed(q=term), expected)

    def test_filter_on_status_priority_handler_department_and_location(self):
        for params in [
            {"status": Ticket.IN_PROGRESS},
            {"priority__exact": Ticket.HIGH},
            {"handler__id__exact": self.it.pk},
            {"department__id__exact": self.drift.pk},
            {"location__id__exact": self.oslo.pk},
        ]:
            with self.subTest(params=params):
                self.assertEqual(self.listed(**params), {"Skriveren virker ikke"})


class ListErgonomicsTests(ListTests):
    def test_the_open_filter_leaves_out_resolved_tickets_and_shows_as_chosen(self):
        Ticket.objects.create(reporter=self.ola, description="Ferdig", status=Ticket.RESOLVED, resolution="Byttet")
        self.assertEqual(self.listed(status="open"), {"Skjermen er svart", "Skriveren virker ikke"})
        page = self.client.get(LIST_URL, {"status": "open"}).content.decode()
        self.assertRegex(page, r'<li class="selected">\s*<a href="\?status=open"')

    def test_the_list_shows_status_and_priority_with_the_legend(self):
        page = self.client.get(LIST_URL)
        self.assertRegex(page_text(page), r"Skriveren virker ikke\W+Under behandling\W+Høy")
        self.assertContains(page, 'href="#s-progress"')

    def act(self, action, *tickets):
        return self.client.post(LIST_URL, {"action": action, "_selected_action": [t.pk for t in tickets]}, follow=True)

    def test_it_assigns_tickets_to_itself_and_the_log_records_it(self):
        response = self.act("assign_to_me", self.ticket)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.handler, self.it)
        self.assertIn("Du er behandler for 1 henvendelse.", page_text(response))
        self.assertTrue(AuditEntry.objects.filter(object_repr=str(self.ticket), field="behandler").exists())

    def test_it_moves_tickets_to_under_behandling(self):
        self.act("set_in_progress", self.ticket)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.IN_PROGRESS)

    def test_roles_that_only_read_get_no_actions(self):
        for role in ["Ledelse", "Avdelingsleder"]:
            with self.subTest(role=role):
                self.client.force_login(make_user(f"leser-{role}", role, department=self.salg))
                self.assertNotContains(self.client.get(LIST_URL), 'value="assign_to_me"')

    def test_the_handler_and_equipment_fields_have_no_add_or_edit_icons(self):
        page = self.client.get(change_url(self.ticket))
        for name in ["handler", "equipment"]:
            with self.subTest(field=name):
                self.assertNotContains(page, f'id="add_id_{name}"')
                self.assertNotContains(page, f'id="change_id_{name}"')


class HandleTests(TicketAdminTestCase):
    def test_it_sets_handler_priority_equipment_resolution_and_status(self):
        laptop = Equipment.objects.create(
            category=Category.objects.create(name="Laptop"), location=self.bergen, serial_number="SN-1",
        )
        response = self.client.post(change_url(self.ticket), self.form(
            handler=self.it.pk, priority=Ticket.HIGH, equipment=laptop.pk,
            resolution="Byttet kabel", status=Ticket.RESOLVED,
        ))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.kari)
        page = self.client.get(f"/tickets/{self.ticket.pk}/")
        shown = page.context["ticket"]
        self.assertEqual(
            (shown.handler, shown.get_priority_display(), shown.equipment, shown.resolution, shown.get_status_display()),
            (self.it, "Høy", laptop, "Byttet kabel", "Løst"),
        )
        text = page_text(page)
        for read_in_order in [r"Behandler\W+Ivar Tangen", r"Prioritet\W+Høy", r"Status\W+Løst",
                              rf"Utstyr\W+{re.escape(str(laptop))}", r"Løsning\W+Byttet kabel"]:
            with self.subTest(read_in_order=read_in_order):
                self.assertRegex(text, read_in_order)

    def test_only_users_with_the_role_it_can_be_handler(self):
        response = self.client.post(change_url(self.ticket), self.form(handler=self.ola.pk))
        self.assertEqual(response.status_code, 200)
        self.assertIn("handler", response.context["adminform"].form.errors)
        self.assertEqual(
            {str(u) for u in response.context["adminform"].form.fields["handler"].queryset}, {"it"},
        )

    def test_it_moves_the_ticket_between_the_statuses_after_ny(self):
        for status in [Ticket.IN_PROGRESS, Ticket.WAITING, Ticket.IN_PROGRESS]:
            with self.subTest(status=status):
                self.assertEqual(self.client.post(change_url(self.ticket), self.form(status=status)).status_code, 302)

    def test_setting_the_status_back_to_ny_is_refused(self):
        self.client.post(change_url(self.ticket), self.form(status=Ticket.IN_PROGRESS))
        response = self.client.post(change_url(self.ticket), self.form(status=Ticket.NEW))
        self.assertEqual(response.status_code, 200)
        self.assertIn("En henvendelse kan ikke settes tilbake til Ny.", self.errors(response))

    def test_resolved_without_a_resolution_is_refused(self):
        response = self.client.post(change_url(self.ticket), self.form(status=Ticket.RESOLVED, resolution=" "))
        self.assertEqual(response.status_code, 200)
        self.assertIn("Fyll ut løsningen før henvendelsen settes til Løst.", self.errors(response))

    def test_ny_can_stay_ny_while_it_sets_the_other_fields(self):
        self.assertEqual(self.client.post(change_url(self.ticket), self.form(priority=Ticket.LOW)).status_code, 302)

    def test_it_registers_a_ticket_on_behalf_of_an_employee(self):
        response = self.client.post(f"{LIST_URL}add/", {
            **self.form(), "reporter": self.ola.pk, "description": "Får ikke logget inn",
        })
        self.assertEqual(response.status_code, 302)
        response = self.client.get(LIST_URL, {"q": "logget inn"})
        self.assertEqual(
            [(str(t.reporter), str(t.department), str(t.location)) for t in response.context["cl"].result_list],
            [("ola", "Drift", "Oslo")],
        )


class CommentTests(TicketAdminTestCase):
    def test_it_and_the_reporter_see_each_others_comments(self):
        response = self.client.post(change_url(self.ticket), self.form(**{"comments-0-text": "Har du prøvd en annen kabel?"}))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.kari)
        self.client.post(f"/tickets/{self.ticket.pk}/", {"text": "Ja, det hjalp ikke"})
        page = self.client.get(f"/tickets/{self.ticket.pk}/")
        self.assertContains(page, "Har du prøvd en annen kabel?")
        self.assertContains(page, "Ja, det hjalp ikke")
        self.client.force_login(self.it)
        page = self.client.get(change_url(self.ticket))
        self.assertContains(page, "Har du prøvd en annen kabel?")
        self.assertContains(page, "Ja, det hjalp ikke")


class NoDeletionTests(TicketAdminTestCase):
    def test_nobody_can_delete_tickets_or_comments(self):
        self.client.post(change_url(self.ticket), self.form(**{"comments-0-text": "Første svar"}))
        comment = self.ticket.comments.get()
        root = get_user_model().objects.create_superuser(username="root", password="x")
        for user in [self.it, root]:
            self.client.force_login(user)
            with self.subTest(user=user.username):
                url = f"{LIST_URL}{self.ticket.pk}/delete/"
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
                self.client.post(LIST_URL, {
                    "action": "delete_selected", "_selected_action": [self.ticket.pk], "post": "yes",
                })
                existing = {
                    "comments-TOTAL_FORMS": "2", "comments-INITIAL_FORMS": "1",
                    "comments-0-id": comment.pk, "comments-0-ticket": self.ticket.pk, "comments-1-text": "",
                }
                for attempt in [{"comments-0-text": "Endret"}, {"comments-0-DELETE": "on"}]:
                    self.client.post(change_url(self.ticket), self.form(**existing, **attempt))
                page = self.client.get(change_url(self.ticket))
                self.assertEqual(page.status_code, 200)
                self.assertContains(page, "Første svar")
                self.assertNotContains(page, "Endret")


class ManagementReadOnlyTests(TicketAdminTestCase):
    def test_ledelse_reads_tickets_and_comments_but_cannot_change_them(self):
        self.client.post(change_url(self.ticket), self.form(**{"comments-0-text": "Første svar"}))
        self.client.force_login(make_user("ledelse", "Ledelse"))
        self.assertContains(self.client.get(LIST_URL), "Skjermen er svart")
        page = self.client.get(change_url(self.ticket))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Første svar")
        self.assertNotContains(page, 'name="_save"')
        self.assertNotContains(page, 'name="comments-0-text"')
        self.assertEqual(self.client.get(f"{LIST_URL}add/").status_code, 403)
        response = self.client.post(change_url(self.ticket), self.form(
            priority=Ticket.HIGH, **{"comments-0-text": "Fra ledelsen"},
        ))
        self.assertEqual(response.status_code, 403)
        self.client.force_login(self.it)
        page = self.client.get(change_url(self.ticket))
        self.assertNotContains(page, "Fra ledelsen")
        self.assertEqual(page.context["original"].priority, Ticket.NORMAL)


class PeopleByNameTests(TicketAdminTestCase):
    def test_lists_filters_and_choices_name_people_by_full_name(self):
        self.ticket.handler = self.it
        self.ticket.save()
        page = self.client.get(LIST_URL)
        self.assertRegex(page_text(page), r"Kari Nordmann\W+Ivar Tangen")
        self.assertIn("?handler__id__exact=%d" % self.it.pk, page.content.decode())
        self.assertRegex(page.content.decode(), r'handler__id__exact=%d"[^>]*>Ivar Tangen<' % self.it.pk)
        self.assertContains(self.client.get(change_url(self.ticket)), f'<option value="{self.it.pk}" selected>Ivar Tangen</option>', html=True)

    def test_the_change_log_still_stores_usernames_and_shows_full_names(self):
        self.client.post(LIST_URL, {"action": "assign_to_me", "_selected_action": [self.ticket.pk]})
        entry = AuditEntry.objects.get(field="behandler")
        self.assertEqual((entry.performed_by, entry.new_value), ("it", "it"))
        page = self.client.get("/admin/audit/auditentry/", {"field": "behandler"})
        self.assertRegex(page_text(page), r"Ivar Tangen\W+endret")


class FormQueryTests(TicketAdminTestCase):
    def queries_to_open_the_form(self):
        with CaptureQueriesContext(connection) as captured:
            self.assertEqual(self.client.get(change_url(self.ticket)).status_code, 200)
        return len(captured)

    def test_opening_a_ticket_costs_the_same_queries_with_more_equipment(self):
        for name in ("Bærbar", "Skjerm", "Telefon"):
            Equipment.objects.create(category=Category.objects.create(name=name), location=self.oslo)
        before = self.queries_to_open_the_form()
        for category in Category.objects.all():
            Equipment.objects.bulk_create(Equipment(category=category, location=self.oslo) for _ in range(5))
        self.assertEqual(self.queries_to_open_the_form(), before)
