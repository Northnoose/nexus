"""The change log as IT and Ledelse see it in the admin: what gets logged, by whom, and that nobody can alter it."""
from datetime import datetime

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Q
from django.test import TestCase
from django.utils import timezone

from accounts.tests import make_user
from audit.models import AuditEntry

LOG_URL = "/admin/audit/auditentry/"


class LogAccessTests(TestCase):
    def test_it_and_ledelse_can_read_the_log(self):
        for role in ["IT", "Ledelse"]:
            with self.subTest(role=role):
                self.client.force_login(make_user(role.lower(), role))
                self.assertEqual(self.client.get(LOG_URL).status_code, 200)

    def test_ansatt_and_avdelingsleder_cannot_read_the_log(self):
        for username, roles in [("ansatt", []), ("leder", ["Avdelingsleder"])]:
            with self.subTest(username=username):
                self.client.force_login(make_user(username, *roles))
                self.assertEqual(self.client.get(LOG_URL, follow=True).status_code, 403)


def log_rows(client, **filters):
    """Read the log page as the admin shows it, filtered by query parameters, as (performed_by, action, object, field, old, new) rows."""
    response = client.get(LOG_URL, filters)
    assert response.status_code == 200, response.status_code
    return [
        (e.performed_by, e.get_action_display(), e.object_repr, e.field, e.old_value, e.new_value)
        for e in response.context["cl"].result_list
    ]


class ActorTests(TestCase):
    def test_change_without_a_request_is_logged_as_system(self):
        make_user("ola", first_name="Ola")
        self.client.force_login(make_user("it", "IT"))
        rows = log_rows(self.client, q="ola")
        self.assertIn(("system", "opprettet", "ola", "fornavn", "", "Ola"), rows)
        self.assertIn(("system", "rolle lagt til", "ola", "rolle", "", "Ansatt"), rows)


class LoginTests(TestCase):
    def setUp(self):
        User = get_user_model()
        User.objects.create_user(username="kari", password="riktig-passord-1")
        self.it = make_user("it", "IT")

    def test_login_is_logged_with_the_user_as_actor(self):
        self.client.post("/login/", {"username": "kari", "password": "riktig-passord-1"})
        self.client.force_login(self.it)
        self.assertIn(("kari", "innlogging", "kari", "", "", ""), log_rows(self.client, action="login"))

    def test_failed_login_stores_the_username_but_never_the_password(self):
        self.client.post("/login/", {"username": "kari", "password": "feil-passord-9"})
        self.client.force_login(self.it)
        self.assertEqual(
            log_rows(self.client, action="login_failed"),
            [("system", "mislykket innlogging", "kari", "", "", "")],
        )
        self.assertNotContains(self.client.get(LOG_URL), "feil-passord-9")
        self.assertFalse(
            AuditEntry.objects.filter(
                Q(old_value__contains="feil-passord") | Q(new_value__contains="feil-passord")
                | Q(object_repr__contains="feil-passord")
            ).exists()
        )

    def test_failed_login_with_an_unknown_username_stores_no_username(self):
        self.client.post("/login/", {"username": "riktig-passord-1", "password": "x"})
        self.client.force_login(self.it)
        self.assertEqual(
            log_rows(self.client, action="login_failed"),
            [("system", "mislykket innlogging", "(ukjent brukernavn)", "", "", "")],
        )
        self.assertFalse(AuditEntry.objects.filter(object_repr__contains="riktig-passord").exists())


class ReadOnlyTests(TestCase):
    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser(username="root", password="x")
        )
        self.entry = AuditEntry.objects.filter(object_repr="root").first()

    def test_superuser_cannot_add_change_or_delete_entries(self):
        url = f"{LOG_URL}{self.entry.pk}/"
        for method, path, data in [
            ("get", f"{LOG_URL}add/", {}),
            ("post", f"{LOG_URL}add/", {"action": "login", "object_type": "bruker", "object_repr": "x"}),
            ("post", f"{url}change/", {"new_value": "forfalsket"}),
            ("get", f"{url}delete/", {}),
            ("post", f"{url}delete/", {"post": "yes"}),
        ]:
            with self.subTest(method=method, path=path):
                self.assertEqual(getattr(self.client, method)(path, data).status_code, 403)
        self.client.post(LOG_URL, {"action": "delete_selected", "_selected_action": [self.entry.pk], "post": "yes"})
        self.entry.refresh_from_db()
        self.assertNotEqual(self.entry.new_value, "forfalsket")

    def test_superuser_can_read_an_entry(self):
        response = self.client.get(f"{LOG_URL}{self.entry.pk}/change/")
        self.assertContains(response, "root")
        self.assertNotContains(response, 'name="_save"')


class AdminChangeTests(TestCase):
    def setUp(self):
        self.ola = make_user(
            "ola", first_name="Ola", last_name="Hansen",
            date_joined=timezone.make_aware(datetime(2026, 1, 5, 9, 0)),
        )
        self.client.force_login(make_user("it", "IT"))

    def post_user(self, roles=("Ansatt",), **changes):
        """Save Ola through the user change form in the admin, as IT."""
        data = {
            "username": "ola", "first_name": "Ola", "last_name": "Hansen", "email": "",
            "is_active": "on", "date_joined_0": "05.01.2026", "date_joined_1": "09:00:00",
            "groups": list(Group.objects.filter(name__in=roles).exclude(name="Ansatt").values_list("pk", flat=True)),
            **changes,
        }
        response = self.client.post(f"/admin/accounts/user/{self.ola.pk}/change/", data)
        self.assertEqual(response.status_code, 302, response.content.decode()[-3000:])

    def test_changing_a_user_logs_one_entry_per_changed_field(self):
        self.post_user(first_name="Ole", email="ole@nexus.no")
        self.assertCountEqual(
            log_rows(self.client, action="changed", q="ola"),
            [
                ("it", "endret", "ola", "fornavn", "Ola", "Ole"),
                ("it", "endret", "ola", "e-postadresse", "", "ole@nexus.no"),
            ],
        )

    def test_adding_and_removing_a_role_is_logged(self):
        self.post_user(roles=("Ansatt", "Ledelse"))
        self.post_user(roles=("Ansatt",))
        self.assertEqual(
            log_rows(self.client, action__in="role_added,role_removed", q="ola")[:2],
            [
                ("it", "rolle fjernet", "ola", "rolle", "Ledelse", ""),
                ("it", "rolle lagt til", "ola", "rolle", "", "Ledelse"),
            ],
        )
