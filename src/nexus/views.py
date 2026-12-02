"""Project-level views."""
from django.db.models import Count
from django.shortcuts import render

from accounts.models import Location
from accounts.roles import DEPARTMENT_MANAGER, IT, MANAGEMENT, in_own_department
from audit.models import AuditEntry
from inventory.models import Equipment
from support.models import Ticket


def overview(request):
    """Render the overview: the report button, own open tickets and own equipment for everyone, organisation figures for IT and Ledelse, and the department's counts for Avdelingsleder (ADR 0019)."""
    context = {
        "open_tickets": request.user.tickets.exclude(status=Ticket.RESOLVED),
        "my_equipment": request.user.equipment.select_related("category"),
    }
    roles = set(request.user.groups.values_list("name", flat=True))
    if roles & {IT, MANAGEMENT}:
        context["organisation"] = organisation_figures()
        context["links"] = IT in roles
    if DEPARTMENT_MANAGER in roles:
        context["department_open_tickets"] = in_own_department(
            request.user, Ticket.objects.exclude(status=Ticket.RESOLVED), "department"
        ).count()
        context["department_equipment"] = in_own_department(
            request.user, Equipment.objects.exclude(status=Equipment.RETIRED),
            "assigned_to__department", "responsible_department",
        ).count()
    return render(request, "overview.html", context)


def organisation_figures():
    """Gather the IT and Ledelse overview: open tickets per status, new tickets without a handler, equipment per location and status, equipment held by deactivated users (ADR 0013) and the ten latest changes."""
    counts = dict(Ticket.objects.values_list("status").annotate(n=Count("pk")))
    equipment = {
        (location, status): n
        for location, status, n in Equipment.objects.values_list("location", "status").annotate(n=Count("pk"))
    }
    return {
        "tickets_per_status": [
            (status, label, counts.get(status, 0)) for status, label in Ticket.STATUSES
            if status != Ticket.RESOLVED
        ],
        "unhandled_tickets": Ticket.objects.filter(status=Ticket.NEW, handler=None),
        "equipment_statuses": [label for _, label in Equipment.STATUSES],
        "equipment_per_location": [
            (location, [equipment.get((location.pk, status), 0) for status, _ in Equipment.STATUSES])
            for location in Location.objects.all()
        ],
        "deactivated_holders_equipment": Equipment.objects.filter(
            assigned_to__is_active=False
        ).select_related("category", "assigned_to"),
        "latest_changes": AuditEntry.objects.select_related("actor")[:10],
    }
