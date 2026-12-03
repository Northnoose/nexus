"""Avdelingsleder in the admin and on the overview: users, equipment and tickets of their own department only (ADR 0014, 0019)."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from accounts.models import Department, Location
from accounts.test_user_admin import change_form
from accounts.tests import make_user
from inventory.models import Category, Equipment
from nexus.testing import page_links, page_text
from support.models import Comment, Ticket

User = get_user_model()
USERS_URL = "/admin/accounts/user/"
EQUIPMENT_URL = "/admin/inventory/equipment/"
TICKETS_URL = "/admin/support/ticket/"


class DepartmentManagerTestCase(TestCase):
    def setUp(self):
        self.sales = Department.objects.create(name="Salg")
        self.finance = Department.objects.create(name="Økonomi")
        self.oslo = Location.objects.create(name="Oslo")
        self.bergen = Location.objects.create(name="Bergen")
        self.manager = make_user("leder", "Avdelingsleder", department=self.sales, location=self.oslo)
        self.ola = make_user("ola", department=self.sales, location=self.oslo, first_name="Ola")
        self.kari = make_user("kari", department=self.finance, location=self.oslo, first_name="Kari")
        self.client.force_login(self.manager)


class UserScopeTests(DepartmentManagerTestCase):
    def test_manager_sees_only_users_in_own_department(self):
        page = self.client.get(USERS_URL)
        self.assertContains(page, "ola")
        self.assertNotContains(page, "kari")

    def test_users_in_other_departments_cannot_be_reached_by_url(self):
        url = f"{USERS_URL}{self.kari.pk}/"
        self.assertRedirects(self.client.get(f"{url}change/"), "/admin/")
        self.assertEqual(self.client.get(f"{url}password/").status_code, 403)
        self.client.post(f"{url}change/", change_form(self.kari, first_name="Endret"))
        self.kari.refresh_from_db()
        self.assertEqual(self.kari.first_name, "Kari")


class CreateEmployeeTests(DepartmentManagerTestCase):
    def test_new_user_gets_the_managers_department_and_only_the_role_ansatt(self):
        response = self.client.post(f"{USERS_URL}add/", {
            "username": "per",
            "usable_password": "true",
            "password1": "start-passord-42",
            "password2": "start-passord-42",
            "location": self.bergen.pk,
            "department": self.finance.pk,
            "groups": [g.pk for g in Group.objects.filter(name="IT")],
            "is_superuser": "on",
        }, follow=True)
        self.assertContains(response, "ble lagt til")
        self.client.force_login(make_user("direktor", "Ledelse"))
        self.assertContains(self.client.get(USERS_URL, {"department__id__exact": self.sales.pk}), ">per<")
        self.assertContains(self.client.get(USERS_URL, {"location__id__exact": self.bergen.pk}), ">per<")
        self.assertContains(self.client.get(USERS_URL, {"groups__id__exact": Group.objects.get(name="Ansatt").pk}), ">per<")
        for role in ["Avdelingsleder", "IT", "Ledelse"]:
            with self.subTest(role=role):
                page = self.client.get(USERS_URL, {"groups__id__exact": Group.objects.get(name=role).pk})
                self.assertNotContains(page, ">per<")
        self.client.force_login(User.objects.get(username="per"))
        self.assertEqual(self.client.get("/admin/", follow=True).status_code, 403)


class ChangeEmployeeTests(DepartmentManagerTestCase):
    def test_manager_changes_name_location_and_job_title_and_deactivates(self):
        url = f"{USERS_URL}{self.ola.pk}/change/"
        response = self.client.post(url, change_form(
            self.ola, first_name="Olav", last_name="Hansen", location=self.bergen.pk, job_title="Selger",
        ))
        self.assertEqual(response.status_code, 302)
        page = self.client.get(url)
        for value in ['value="Olav"', 'value="Hansen"', 'value="Selger"', f'<option value="{self.bergen.pk}" selected>']:
            self.assertContains(page, value)
        self.ola.refresh_from_db()
        self.assertEqual(self.client.post(url, change_form(self.ola, is_active="")).status_code, 302)
        self.assertContains(self.client.get(USERS_URL, {"active": "no"}), ">ola<")

    def test_manager_cannot_reactivate_a_deactivated_employee(self):
        self.ola.is_active = False
        self.ola.save()
        url = f"{USERS_URL}{self.ola.pk}/change/"
        self.assertNotContains(self.client.get(url), 'name="is_active"')
        response = self.client.post(url, change_form(self.ola, is_active="on", end_date=""))
        self.assertEqual(response.status_code, 403)
        self.ola.refresh_from_db()
        self.assertFalse(self.ola.is_active)

        self.client.force_login(make_user("it", "IT"))
        self.assertEqual(self.client.post(url, change_form(self.ola, is_active="on", end_date="")).status_code, 302)
        self.ola.refresh_from_db()
        self.assertTrue(self.ola.is_active)

    def test_manager_cannot_set_the_end_date(self):
        url = f"{USERS_URL}{self.ola.pk}/change/"
        self.assertNotContains(self.client.get(url), 'name="end_date"')
        self.client.post(url, change_form(self.ola, end_date="2027-01-31"))
        self.ola.refresh_from_db()
        self.assertIsNone(self.ola.end_date)

    def test_manager_cannot_change_roles_department_or_superuser_status(self):
        it = Group.objects.get(name="IT")
        self.client.post(f"{USERS_URL}{self.ola.pk}/change/", change_form(
            self.ola, department=self.finance.pk, groups=[it.pk], is_superuser="on", is_staff="on",
        ))
        self.assertContains(self.client.get(USERS_URL), ">ola<")
        self.client.force_login(self.ola)
        self.assertEqual(self.client.get("/admin/", follow=True).status_code, 403)

    def test_manager_cannot_change_users_with_another_role_than_ansatt(self):
        colleague = make_user("it-salg", "IT", department=self.sales, first_name="Ida")
        url = f"{USERS_URL}{colleague.pk}/change/"
        self.assertNotContains(self.client.get(url), 'name="first_name"')
        response = self.client.post(url, change_form(colleague, first_name="Endret", is_active=""))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get(f"{USERS_URL}{colleague.pk}/password/").status_code, 403)
        self.client.force_login(colleague)
        self.assertEqual(self.client.get("/admin/").status_code, 200)

    def test_manager_cannot_change_a_superuser_in_the_department_or_themselves(self):
        root = User.objects.create_superuser("root", password="x", department=self.sales, first_name="Rot")
        for user in [root, self.manager]:
            with self.subTest(user=user.username):
                url = f"{USERS_URL}{user.pk}/"
                self.assertNotContains(self.client.get(f"{url}change/"), 'name="first_name"')
                response = self.client.post(f"{url}change/", change_form(user, first_name="Endret"))
                self.assertEqual(response.status_code, 403)
                self.assertEqual(self.client.get(f"{url}password/").status_code, 403)
                user.refresh_from_db()
                self.assertNotEqual(user.first_name, "Endret")


class PasswordTests(DepartmentManagerTestCase):
    def test_manager_cannot_set_an_employees_password_and_sees_no_link_to_it(self):
        url = f"{USERS_URL}{self.ola.pk}/password/"
        self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(url, {
            "usable_password": "true", "password1": "overtatt-99", "password2": "overtatt-99",
        })
        self.assertEqual(response.status_code, 403)
        self.ola.refresh_from_db()
        self.assertTrue(self.ola.check_password("x"))
        links = page_links(self.client.get(f"{USERS_URL}{self.ola.pk}/change/"))
        self.assertEqual({link for link in links if link.endswith("password/")}, {"/password/"})

    def test_it_still_sets_the_password_of_the_same_employee(self):
        self.client.force_login(make_user("it", "IT"))
        response = self.client.post(f"{USERS_URL}{self.ola.pk}/password/", {
            "usable_password": "true", "password1": "nytt-passord-77", "password2": "nytt-passord-77",
        })
        self.assertEqual(response.status_code, 302)
        self.ola.refresh_from_db()
        self.assertTrue(self.ola.check_password("nytt-passord-77"))

    def test_manager_still_gives_a_new_employee_a_start_password(self):
        self.client.post(f"{USERS_URL}add/", {
            "username": "per", "usable_password": "true",
            "password1": "start-passord-42", "password2": "start-passord-42",
        })
        self.client.logout()
        self.assertRedirects(
            self.client.post("/login/", {"username": "per", "password": "start-passord-42"}), "/"
        )


class EquipmentTestCase(DepartmentManagerTestCase):
    def setUp(self):
        super().setUp()
        self.laptop = Category.objects.create(name="Laptop")
        self.monitor = Category.objects.create(name="Monitor")
        self.per = make_user("per", department=self.sales, location=self.bergen)
        for serial, fields in [
            ("SN-OLA", {"status": "in_use", "assigned_to": self.ola}),
            ("SN-SALG", {"status": "in_use", "responsible_department": self.sales}),
            ("SN-KARI", {"status": "in_use", "assigned_to": self.kari}),
            ("SN-OKO", {"status": "in_use", "responsible_department": self.finance}),
            ("SN-LAGER", {"status": "available"}),
            ("SN-REP", {"status": "in_repair", "responsible_department": self.sales}),
        ]:
            Equipment.objects.create(category=self.laptop, location=self.oslo, serial_number=serial, **fields)
        self.ids = dict(Equipment.objects.values_list("serial_number", "pk"))

    def url(self, serial):
        return f"{EQUIPMENT_URL}{self.ids[serial]}/change/"

    def form(self, **changes):
        """The admin form data for SN-OLA as it stands, with the given changes."""
        return {
            "category": self.laptop.pk, "location": self.oslo.pk, "status": "in_use",
            "assigned_to": self.ola.pk, "responsible_department": "", "serial_number": "SN-OLA",
            "note": "", "legacy_id": "", **changes,
        }

    def listed(self, **params):
        response = self.client.get(EQUIPMENT_URL, params)
        self.assertEqual(response.status_code, 200)
        return {e.serial_number for e in response.context["cl"].result_list}


class EquipmentScopeTests(EquipmentTestCase):
    def test_manager_sees_equipment_held_by_the_department_or_its_people(self):
        self.assertEqual(self.listed(), {"SN-OLA", "SN-SALG", "SN-REP"})

    def test_equipment_outside_the_department_cannot_be_reached_by_url(self):
        for serial in ["SN-KARI", "SN-OKO", "SN-LAGER"]:
            with self.subTest(serial=serial):
                self.assertRedirects(self.client.get(self.url(serial)), "/admin/")
                self.client.post(self.url(serial), self.form(serial_number=serial, note="Endret"))
        self.client.force_login(make_user("direktor", "Ledelse"))
        self.assertEqual(self.client.get(EQUIPMENT_URL, {"q": "Endret"}).context["cl"].result_count, 0)


class MoveEquipmentTests(EquipmentTestCase):
    def test_manager_moves_equipment_to_another_employee_and_location(self):
        response = self.client.post(self.url("SN-OLA"), self.form(assigned_to=self.per.pk, location=self.bergen.pk))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.listed(q="per", location__id__exact=self.bergen.pk), {"SN-OLA"})

    def test_manager_moves_only_to_active_employees_in_the_department(self):
        gone = make_user("borte", department=self.sales, is_active=False)
        for holder in [self.kari, gone]:
            with self.subTest(holder=holder.username):
                response = self.client.post(self.url("SN-OLA"), self.form(assigned_to=holder.pk))
                self.assertEqual(response.status_code, 200)
                self.assertIn("assigned_to", response.context["adminform"].form.errors)

    def test_manager_takes_equipment_back_to_stock(self):
        response = self.client.post(self.url("SN-OLA"), self.form(status="available", assigned_to=""))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(make_user("it", "IT"))
        self.assertEqual(self.listed(status="available"), {"SN-LAGER", "SN-OLA"})


class EquipmentLimitTests(EquipmentTestCase):
    def test_manager_cannot_register_equipment(self):
        self.assertEqual(self.client.get(f"{EQUIPMENT_URL}add/").status_code, 403)

    def test_manager_sets_only_available_or_in_use(self):
        for status in ["in_repair", "retired"]:
            with self.subTest(status=status):
                response = self.client.post(self.url("SN-OLA"), self.form(status=status, assigned_to=""))
                self.assertEqual(response.status_code, 200)
                self.assertIn("status", response.context["adminform"].form.errors)

    def test_manager_cannot_change_category_or_responsible_department(self):
        self.client.post(self.url("SN-OLA"), self.form(category=self.monitor.pk, responsible_department=self.finance.pk))
        self.assertEqual(self.listed(category__id__exact=self.laptop.pk), {"SN-OLA", "SN-SALG", "SN-REP"})

    def test_equipment_in_repair_is_read_only_for_the_manager(self):
        page = self.client.get(self.url("SN-REP"))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="_save"')
        response = self.client.post(self.url("SN-REP"), self.form(serial_number="SN-REP", status="in_use", assigned_to=""))
        self.assertEqual(response.status_code, 403)


class EquipmentHistoryTests(EquipmentTestCase):
    def test_manager_sees_the_history_of_equipment_but_not_the_change_log(self):
        self.client.post(self.url("SN-OLA"), self.form(assigned_to=self.per.pk))
        history = self.client.get(self.url("SN-OLA")).context["history"]
        self.assertIn(("leder", "tildelt", "ola", "per"), [(e.performed_by, e.field, e.old_value, e.new_value) for e in history])
        self.assertEqual(self.client.get("/admin/audit/auditentry/").status_code, 403)


class TicketTests(DepartmentManagerTestCase):
    def setUp(self):
        super().setUp()
        self.ours = Ticket.objects.create(reporter=self.ola, description="Skriveren i Salg er tom")
        self.theirs = Ticket.objects.create(reporter=self.kari, description="Regnearket krasjer")
        Comment.objects.create(ticket=self.ours, author=self.ola, text="Fortsatt tom")

    def test_manager_reads_the_departments_tickets_without_changing_them(self):
        self.assertContains(self.client.get(TICKETS_URL), "Skriveren i Salg er tom")
        self.assertNotContains(self.client.get(TICKETS_URL), "Regnearket krasjer")
        url = f"{TICKETS_URL}{self.ours.pk}/change/"
        page = self.client.get(url)
        self.assertContains(page, "Fortsatt tom")
        self.assertNotContains(page, 'name="_save"')
        response = self.client.post(url, {"status": "in_progress", "priority": "high", "resolution": ""})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get(f"{TICKETS_URL}add/").status_code, 403)

    def test_tickets_from_other_departments_cannot_be_reached_by_url(self):
        self.assertRedirects(self.client.get(f"{TICKETS_URL}{self.theirs.pk}/change/"), "/admin/")


class OverviewTests(EquipmentTestCase):
    def setUp(self):
        super().setUp()
        for reporter, status in [(self.ola, "new"), (self.per, "waiting"), (self.ola, "resolved"), (self.kari, "new")]:
            Ticket.objects.create(reporter=reporter, description=f"{reporter.username} {status}", status=status, resolution="Fikset")
        Equipment.objects.create(category=self.laptop, location=self.oslo, status="retired", responsible_department=self.sales)

    def test_manager_sees_counts_for_the_department_with_links_to_the_admin(self):
        page = self.client.get("/")
        self.assertEqual((page.context["department_open_tickets"], page.context["department_equipment"]), (2, 3))
        self.assertTrue({f"{TICKETS_URL}?status__in=new,in_progress,waiting", EQUIPMENT_URL} <= page_links(page))
        self.assertRegex(page_text(page), r"henvendelser i avdelingen\D*2\b")
        self.assertRegex(page_text(page), r"Utstyr i avdelingen\D*3\b")
        listed = self.client.get(f"{TICKETS_URL}?status__in=new,in_progress,waiting").context["cl"].result_list
        self.assertEqual({t.description for t in listed}, {"ola new", "per waiting"})

    def test_employees_do_not_see_the_department_counts(self):
        self.client.force_login(self.ola)
        page = self.client.get("/")
        for key in ["department_open_tickets", "department_equipment"]:
            self.assertNotIn(key, page.context)
        self.assertNotIn("i avdelingen", page_text(page))
