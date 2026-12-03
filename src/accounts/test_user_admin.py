"""User administration for IT: creating users, roles, deactivation, departments and locations, no deletion."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from accounts.models import Department, Location
from accounts.tests import make_user
from inventory.models import Category, Equipment

User = get_user_model()


class CreateUserTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user("it", "IT"))
        self.sales = Department.objects.create(name="Salg")
        self.bergen = Location.objects.create(name="Bergen")

    def test_it_creates_a_user_who_is_ansatt_and_logs_in_with_the_start_password(self):
        response = self.client.post("/admin/accounts/user/add/", {
            "username": "ola",
            "usable_password": "true",
            "password1": "start-passord-42",
            "password2": "start-passord-42",
            "department": self.sales.pk,
            "location": self.bergen.pk,
        })
        self.assertEqual(response.status_code, 302)
        self.client.logout()
        self.assertRedirects(
            self.client.post("/login/", {"username": "ola", "password": "start-passord-42"}), "/"
        )
        self.client.force_login(make_user("leder", "Ledelse"))
        page = self.client.get(f"/admin/accounts/user/{User.objects.get(username='ola').pk}/change/")
        self.assertContains(page, "Salg")
        self.assertContains(page, "Bergen")
        self.assertContains(page, "Ansatt")


def change_form(user, **fields):
    """The admin change form for a user as IT would post it, with the given fields changed."""
    data = {
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "job_title": user.job_title,
        "department": user.department_id or "",
        "location": user.location_id or "",
        "end_date": user.end_date or "",
        "is_active": "on" if user.is_active else "",
        "groups": [g.pk for g in user.groups.exclude(name="Ansatt")],
    }
    data.update(fields)
    return {k: v for k, v in data.items() if v != ""}


class RoleAssignmentTests(TestCase):
    def setUp(self):
        self.it = make_user("it", "IT")
        self.ola = make_user("ola")
        self.url = f"/admin/accounts/user/{self.ola.pk}/change/"
        self.client.force_login(self.it)

    def test_it_grants_and_removes_the_staff_roles_and_ansatt_stays(self):
        staff_roles = Group.objects.filter(name__in=["Avdelingsleder", "IT", "Ledelse"])
        response = self.client.post(self.url, change_form(self.ola, groups=[g.pk for g in staff_roles]))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.ola)
        self.assertEqual(self.client.get("/admin/").status_code, 200)

        self.client.force_login(self.it)
        self.assertEqual(self.client.post(self.url, change_form(self.ola, groups=[])).status_code, 302)
        self.client.force_login(self.ola)
        self.assertEqual(self.client.get("/admin/", follow=True).status_code, 403)
        self.client.force_login(make_user("leder", "Ledelse"))
        self.assertContains(self.client.get(self.url), "Ansatt")

    def test_avdelingsleder_and_ledelse_are_combined_only_with_it(self):
        roles = Group.objects.filter(name__in=["Avdelingsleder", "Ledelse"])
        response = self.client.post(self.url, change_form(self.ola, groups=[g.pk for g in roles]))
        self.assertContains(response, "En bruker kan ikke ha både rollen Avdelingsleder og rollen Ledelse uten også rollen IT.")
        self.assertEqual(set(self.ola.groups.values_list("name", flat=True)), {"Ansatt"})

    def test_avdelingsleder_needs_a_department(self):
        manager = Group.objects.get(name="Avdelingsleder")
        response = self.client.post(self.url, change_form(self.ola, groups=[manager.pk]))
        self.assertContains(response, "En bruker med rollen Avdelingsleder må ha en avdeling.")
        self.assertEqual(set(self.ola.groups.values_list("name", flat=True)), {"Ansatt"})

        sales = Department.objects.create(name="Salg")
        response = self.client.post(self.url, change_form(self.ola, groups=[manager.pk], department=sales.pk))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.ola.groups.filter(name="Avdelingsleder").exists())

    def test_the_admin_calls_them_roles_not_groups(self):
        for viewer in [self.it, make_user("leder", "Ledelse")]:
            with self.subTest(viewer=viewer.username):
                self.client.force_login(viewer)
                page = self.client.get(self.url)
                self.assertContains(page, "Roller")
                self.assertNotContains(page, "rupper")
                page = self.client.get("/admin/accounts/user/")
                self.assertContains(page, 'data-filter-title="rolle"')
                self.assertNotContains(page, "rupper")

    def test_ansatt_is_not_offered_as_a_role_to_tick(self):
        page = self.client.get(self.url)
        self.assertNotContains(page, ">Ansatt<")
        self.assertContains(page, ">Avdelingsleder<")

    def test_it_cannot_make_anyone_superuser(self):
        self.client.post(self.url, change_form(self.ola, is_superuser="on", is_staff="on"))
        self.client.force_login(self.ola)
        self.assertEqual(self.client.get("/admin/", follow=True).status_code, 403)


class DeactivationTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user("it", "IT"))

    def deactivate(self, user, **fields):
        """Untick is_active on the user's admin change form as IT."""
        url = f"/admin/accounts/user/{user.pk}/change/"
        self.assertEqual(self.client.post(url, change_form(user, is_active="", **fields)).status_code, 302)
        return self.client.get(url)

    def test_deactivating_without_end_date_dates_it_today(self):
        page = self.deactivate(make_user("ola"))
        self.assertContains(page, f'value="{timezone.localdate().isoformat()}"')

    def test_deactivating_keeps_an_end_date_already_set(self):
        page = self.deactivate(make_user("ola"), end_date="2026-11-15")
        self.assertContains(page, 'value="2026-11-15"')

    def test_it_deactivates_a_user_who_holds_equipment_and_the_equipment_stays_with_them(self):
        ola = make_user("ola")
        laptop = Equipment.objects.create(
            category=Category.objects.create(name="Laptop"), location=Location.objects.create(name="Oslo"),
            status=Equipment.IN_USE, assigned_to=ola,
        )
        self.deactivate(ola)
        ola.refresh_from_db()
        self.assertFalse(ola.is_active)
        self.assertEqual(ola.end_date, timezone.localdate())
        page = self.client.get(f"/admin/inventory/equipment/{laptop.pk}/change/")
        self.assertContains(page, f'<option value="{ola.pk}" selected>')

    def test_deactivated_user_cannot_log_in(self):
        ola = User.objects.create_user(username="ola", password="start-passord-42")
        self.deactivate(ola)
        self.client.logout()
        response = self.client.post("/login/", {"username": "ola", "password": "start-passord-42"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)


class UserListTests(TestCase):
    def setUp(self):
        make_user("ola", first_name="Ola")
        make_user("kari", first_name="Kari", is_active=False)
        self.client.force_login(make_user("it", "IT"))

    def test_the_list_hides_deactivated_users_until_asked(self):
        page = self.client.get("/admin/accounts/user/")
        self.assertContains(page, ">ola<")
        self.assertNotContains(page, ">kari<")
        page = self.client.get("/admin/accounts/user/", {"active": "no"})
        self.assertContains(page, ">kari<")
        self.assertNotContains(page, ">ola<")
        page = self.client.get("/admin/accounts/user/", {"active": "all"})
        self.assertContains(page, ">kari<")
        self.assertContains(page, ">ola<")


class OrganisationTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user("it", "IT"))

    def test_it_adds_and_renames_departments_and_locations(self):
        for model, path in [(Department, "department"), (Location, "location")]:
            with self.subTest(path=path):
                response = self.client.post(f"/admin/accounts/{path}/add/", {"name": "Marked"})
                self.assertEqual(response.status_code, 302)
                pk = model.objects.get(name="Marked").pk
                url = f"/admin/accounts/{path}/{pk}/change/"
                self.assertEqual(self.client.post(url, {"name": "Markedsføring"}).status_code, 302)
                self.assertContains(self.client.get(f"/admin/accounts/{path}/"), "Markedsføring")


class NoDeletionTests(TestCase):
    def test_neither_it_nor_the_superuser_deletes_users_departments_or_locations(self):
        targets = {
            "user": make_user("ola").pk,
            "department": Department.objects.create(name="Salg").pk,
            "location": Location.objects.create(name="Bergen").pk,
        }
        for actor in [make_user("it", "IT"), User.objects.create_superuser("root", password="x")]:
            self.client.force_login(actor)
            for path, pk in targets.items():
                with self.subTest(actor=actor.username, path=path):
                    url = f"/admin/accounts/{path}/{pk}/delete/"
                    self.assertEqual(self.client.get(url).status_code, 403)
                    self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
                    self.client.post(f"/admin/accounts/{path}/", {
                        "action": "delete_selected", "_selected_action": [pk], "post": "yes",
                    })
                    self.assertEqual(self.client.get(f"/admin/accounts/{path}/{pk}/change/").status_code, 200)


class ManagementReadsUsersTests(TestCase):
    def setUp(self):
        self.ola = make_user("ola")
        self.client.force_login(make_user("leder", "Ledelse"))

    def test_ledelse_reads_users_departments_and_locations(self):
        for url in ["/admin/accounts/user/", f"/admin/accounts/user/{self.ola.pk}/change/",
                    "/admin/accounts/department/", "/admin/accounts/location/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_ledelse_cannot_add_or_change_users(self):
        self.assertEqual(self.client.get("/admin/accounts/user/add/").status_code, 403)
        url = f"/admin/accounts/user/{self.ola.pk}/change/"
        self.assertEqual(self.client.post(url, change_form(self.ola, first_name="Endret")).status_code, 403)
        self.assertNotContains(self.client.get(url), "Endret")
        self.assertEqual(self.client.get(f"/admin/accounts/user/{self.ola.pk}/password/").status_code, 403)


class SuperuserGuardTests(TestCase):
    def setUp(self):
        self.root = User.objects.create_superuser("root", password="root-passord-1")
        self.client.force_login(make_user("it", "IT"))

    def test_it_cannot_change_a_superuser_or_set_their_password(self):
        url = f"/admin/accounts/user/{self.root.pk}/"
        self.assertEqual(self.client.post(f"{url}change/", change_form(self.root, is_active="")).status_code, 403)
        self.assertEqual(self.client.get(f"{url}password/").status_code, 403)
        response = self.client.post(f"{url}password/", {
            "usable_password": "true", "password1": "overtatt-99", "password2": "overtatt-99",
        })
        self.assertEqual(response.status_code, 403)
        self.root.refresh_from_db()
        self.assertTrue(self.root.is_active)
        self.assertTrue(self.root.check_password("root-passord-1"))

    def test_it_still_sets_the_password_of_an_ordinary_user(self):
        ola = make_user("ola")
        response = self.client.post(f"/admin/accounts/user/{ola.pk}/password/", {
            "usable_password": "true", "password1": "nytt-passord-77", "password2": "nytt-passord-77",
        })
        self.assertEqual(response.status_code, 302)
        ola.refresh_from_db()
        self.assertTrue(ola.check_password("nytt-passord-77"))


class RolesAreDefinedInCodeTests(TestCase):
    def test_neither_it_nor_the_superuser_reaches_the_roles_in_the_admin(self):
        it_role = Group.objects.get(name="IT")
        for actor in [make_user("it", "IT"), User.objects.create_superuser("root", password="x")]:
            self.client.force_login(actor)
            for url in ["/admin/auth/group/", f"/admin/auth/group/{it_role.pk}/change/",
                        f"/admin/auth/group/{it_role.pk}/delete/"]:
                with self.subTest(actor=actor.username, url=url):
                    self.assertIn(self.client.get(url).status_code, [403, 404])
                    self.assertIn(self.client.post(url, {"post": "yes"}).status_code, [403, 404])
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)), {"Ansatt", "Avdelingsleder", "IT", "Ledelse"}
        )
