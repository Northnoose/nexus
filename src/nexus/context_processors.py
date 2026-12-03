"""The data every page's frame needs: who is logged in, what role they hold, and which admin destinations the side menu offers them."""
from django.urls import reverse

from accounts.roles import ADMIN_ROLES, DEPARTMENT_MANAGER, EMPLOYEE, IT, has_admin_access

ADMIN_DESTINATIONS = [
    ("support.view_ticket", "admin:support_ticket_changelist", "Henvendelser", "i-inbox"),
    ("inventory.view_equipment", "admin:inventory_equipment_changelist", "Utstyr", "i-laptop"),
    ("accounts.view_user", "admin:accounts_user_changelist", "Brukere", "i-users"),
    ("audit.view_auditentry", "admin:audit_auditentry_changelist", "Endringslogg", "i-history"),
]


def shell(request):
    """Give the frame the user's role label and admin entry, plus admin destinations only for the roles that work in the admin day to day (IT, Avdelingsleder); Ledelse gets the admin entry alone, so its pages carry no action links (ADR 0019)."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    roles = user.role_names()
    staff_roles = [role for role in ADMIN_ROLES if role in roles]
    destinations = []
    if user.is_superuser or roles & {IT, DEPARTMENT_MANAGER}:
        destinations = [
            {"url": reverse(name), "label": label, "icon": icon}
            for perm, name, label, icon in ADMIN_DESTINATIONS
            if user.has_perm(perm)
        ]
    return {
        "admin_access": has_admin_access(user),
        "admin_destinations": destinations,
        "role_label": ", ".join(staff_roles) or EMPLOYEE,
    }
