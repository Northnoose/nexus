"""Roles and access: who reaches the admin, who is sent to login, and which roles every database has."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from accounts.models import Department, Location
from nexus.testing import page_links, page_text

User = get_user_model()


def make_user(username, *roles, **fields):
    """Create a user and add the named roles on top of Ansatt."""
    user = User.objects.create_user(username=username, password="x", **fields)
    user.groups.add(*Group.objects.filter(name__in=roles))
    return user


class RoleTests(TestCase):
    def test_the_four_roles_exist_after_migrate(self):
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            {"Ansatt", "Avdelingsleder", "IT", "Ledelse"},
        )

    def test_every_new_user_is_member_of_ansatt(self):
        user = make_user("kari", "IT")
        self.assertEqual(set(user.groups.values_list("name", flat=True)), {"Ansatt", "IT"})

    def test_user_has_department_location_job_title_and_end_date(self):
        user = make_user(
            "ola",
            department=Department.objects.create(name="Salg"),
            location=Location.objects.create(name="Bergen"),
            job_title="Selger",
            end_date="2026-12-31",
        )
        user.refresh_from_db()
        self.assertEqual(
            (user.department.name, user.location.name, user.job_title, str(user.end_date)),
            ("Salg", "Bergen", "Selger", "2026-12-31"),
        )


class LoginRequiredTests(TestCase):
    def test_login_page_is_open(self):
        self.assertEqual(self.client.get("/login/").status_code, 200)

    def test_a_failed_login_announces_the_error_instead_of_focusing_the_username(self):
        self.assertIn("autofocus", self.client.get("/login/").context["form"].fields["username"].widget.attrs)
        response = self.client.post("/login/", {"username": "kari", "password": "feil"})
        self.assertNotIn("autofocus", response.context["form"].fields["username"].widget.attrs)
        self.assertContains(response, 'role="alert"')

    def test_logging_out_says_so_on_the_login_page(self):
        self.client.force_login(make_user("kari"))
        response = self.client.post("/logout/", follow=True)
        self.assertEqual(response.redirect_chain[-1][0], "/login/?utlogget=1")
        self.assertIn("Du er logget ut.", page_text(response))
        self.assertNotIn("Du er logget ut.", page_text(self.client.get("/login/")))

    def test_anonymous_visitor_is_sent_to_login_from_other_pages(self):
        for url, back_to in [
            ("/", "/"),
            ("/admin/", "/admin/"),
            ("/admin/auth/group/", "/admin/auth/group/"),
            ("/admin/login/", "/admin/"),
        ]:
            with self.subTest(url=url):
                response = self.client.get(url, follow=True)
                self.assertEqual(response.redirect_chain[-1][0], f"/login/?next={back_to}")
                self.assertContains(response, "Logg inn")


class AdminAccessTests(TestCase):
    def test_ansatt_is_refused_the_admin_even_with_is_staff(self):
        self.client.force_login(make_user("ansatt", is_staff=True))
        self.assertEqual(self.client.get("/admin/", follow=True).status_code, 403)

    def test_staff_roles_enter_the_admin_without_is_staff(self):
        for role in ["Avdelingsleder", "IT", "Ledelse"]:
            with self.subTest(role=role):
                self.client.force_login(make_user(role.lower(), role, is_staff=False))
                self.assertEqual(self.client.get("/admin/").status_code, 200)

    def test_deactivated_staff_role_is_sent_to_login_instead_of_the_admin(self):
        self.client.force_login(make_user("it", "IT", is_active=False))
        response = self.client.get("/admin/", follow=True)
        self.assertEqual(response.redirect_chain[-1][0], "/login/?next=/admin/")


class AdminLookTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user("it", "IT", first_name="Ivar"))

    def test_the_admin_uses_the_nexus_theme_and_links_back_to_the_overview(self):
        page = self.client.get("/admin/")
        self.assertContains(page, "nexus/nexus-admin.css")
        self.assertNotContains(page, "admin/css/dark_mode.css")
        self.assertTrue({"/", "/password/"} <= page_links(page))
        text = page_text(page)
        self.assertIn("Til oversikten", text)
        self.assertNotIn("Vis nettsted", text)

    def test_the_admin_password_link_leads_to_the_one_password_page(self):
        self.assertRedirects(self.client.get("/admin/password_change/"), "/password/")

    def test_the_admin_speaks_norwegian_where_django_leaves_english(self):
        page = self.client.get("/admin/inventory/equipment/")
        self.assertContains(page, 'placeholder="Skriv for å filtrere …"')
        self.assertIn("Legg til utstyr", page_text(page))
        self.assertNotIn("Legg til ny utstyr", page_text(page))
