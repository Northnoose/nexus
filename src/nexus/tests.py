"""The overview page, logging in, and the demo fixture."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import Department, Location

User = get_user_model()
DEMO_PASSWORD = "nexus-demo"


class OverviewTests(TestCase):
    def test_overview_shows_who_is_logged_in(self):
        self.client.force_login(
            User.objects.create_user(username="kari", first_name="Kari", last_name="Nordmann")
        )
        self.assertContains(self.client.get("/"), "Innlogget som Kari Nordmann")

    def test_logging_in_lands_on_the_overview(self):
        User.objects.create_user(username="kari", password="hemmelig-123")
        response = self.client.post("/login/", {"username": "kari", "password": "hemmelig-123"})
        self.assertRedirects(response, "/")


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
