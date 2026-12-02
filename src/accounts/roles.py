"""The four roles as Django groups, their permissions (ADR 0015), and who may enter the admin."""
from django.contrib.auth.models import Group, Permission
from django.db.models import Q

EMPLOYEE = "Ansatt"
DEPARTMENT_MANAGER = "Avdelingsleder"
IT = "IT"
MANAGEMENT = "Ledelse"
ADMIN_ROLES = [DEPARTMENT_MANAGER, IT, MANAGEMENT]

ROLE_PERMISSIONS = {
    EMPLOYEE: [],
    DEPARTMENT_MANAGER: [
        "accounts.view_user", "accounts.add_user", "accounts.change_user",
        "inventory.view_equipment", "inventory.change_equipment",
        "support.view_ticket", "support.view_comment",
    ],
    IT: [
        "accounts.view_user", "accounts.add_user", "accounts.change_user",
        "accounts.view_department", "accounts.add_department", "accounts.change_department",
        "accounts.view_location", "accounts.add_location", "accounts.change_location",
        "audit.view_auditentry",
        "inventory.view_category", "inventory.add_category", "inventory.change_category",
        "inventory.view_equipment", "inventory.add_equipment", "inventory.change_equipment",
        "support.view_ticket", "support.add_ticket", "support.change_ticket",
        "support.view_comment", "support.add_comment",
    ],
    MANAGEMENT: [
        "accounts.view_user", "accounts.view_department", "accounts.view_location",
        "audit.view_auditentry",
        "inventory.view_category", "inventory.view_equipment",
        "support.view_ticket", "support.view_comment",
    ],
}


def sync_roles(**kwargs):
    """Create the roles and set their permissions to exactly ROLE_PERMISSIONS; runs after every app's migrations, so the last run sees every permission."""
    for name, perms in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=name)
        wanted = Q(pk__in=[])
        for perm in perms:
            app_label, codename = perm.split(".")
            wanted |= Q(content_type__app_label=app_label, codename=codename)
        group.permissions.set(Permission.objects.filter(wanted))
    employees = Group.objects.get(name=EMPLOYEE)
    employees.user_set.add(*employees.user_set.model.objects.exclude(groups=employees))


def add_new_user_to_employees(sender, instance, created, **kwargs):
    """Make every new user an Ansatt; the other roles come on top (ADR 0005)."""
    if created:
        instance.groups.add(Group.objects.get_or_create(name=EMPLOYEE)[0])


def has_admin_access(user):
    """Decide admin entry by role, never by is_staff; the superuser is the emergency account (ADR 0005, 0008)."""
    return user.is_active and (
        user.is_superuser or user.groups.filter(name__in=ADMIN_ROLES).exists()
    )


def is_department_scoped(user):
    """Tell whether the user's admin access stops at their own department: Avdelingsleder without IT and not the superuser (ADR 0014)."""
    if user.is_superuser:
        return False
    roles = set(user.groups.values_list("name", flat=True))
    return DEPARTMENT_MANAGER in roles and IT not in roles


def in_own_department(user, queryset, *lookups):
    """Keep the rows where any lookup points at the user's department; a manager without a department sees nothing."""
    wanted = Q(pk__in=[])
    if user.department_id is not None:
        for lookup in lookups:
            wanted |= Q(**{lookup: user.department_id})
    return queryset.filter(wanted)
