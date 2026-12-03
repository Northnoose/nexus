"""Project-level views."""
from collections import Counter

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db.models import Case, Count, IntegerField, When
from django.shortcuts import render
from django.urls import reverse

from accounts.models import Location
from accounts.roles import DEPARTMENT_MANAGER, IT, MANAGEMENT, in_own_department
from audit.models import AuditEntry
from inventory.models import Equipment
from support.models import Ticket


def overview(request):
    """Render the overview: the report button, all own tickets with their status and own equipment for everyone, organisation figures for IT and Ledelse, and the department's counts for Avdelingsleder (ADR 0019)."""
    context = {
        "my_tickets": request.user.tickets.order_by(
            Case(When(status=Ticket.RESOLVED, then=1), default=0, output_field=IntegerField()), "-created",
        ),
        "my_equipment": request.user.equipment.select_related("category"),
    }
    roles = request.user.role_names()
    if roles & {IT, MANAGEMENT}:
        context["organisation"] = organisation_figures()
        context["links"] = IT in roles
    if DEPARTMENT_MANAGER in roles:
        context["department_open_tickets"] = in_own_department(
            request.user, Ticket.objects.exclude(status=Ticket.RESOLVED), "department"
        ).count()
        context["department_equipment"] = Equipment.objects.exclude(status=Equipment.RETIRED).of_department(
            request.user.department_id
        ).count()
    return render(request, "overview.html", context)


def organisation_figures():
    """Gather the IT and Ledelse overview: open tickets per status, new tickets without a handler, equipment per location and status with the count in service, equipment held by deactivated users (ADR 0013) and the latest events (ADR 0035)."""
    counts = dict(Ticket.objects.values_list("status").annotate(n=Count("pk")))
    equipment = {
        (location, status): n
        for location, status, n in Equipment.objects.values_list("location", "status").annotate(n=Count("pk"))
    }
    per_location = []
    for location in Location.objects.all():
        row = [equipment.get((location.pk, status), 0) for status, _ in Equipment.STATUSES]
        per_location.append((location, row + [in_service(row)]))
    return {
        "tickets_per_status": [
            (status, label, counts.get(status, 0)) for status, label in Ticket.STATUSES
            if status != Ticket.RESOLVED
        ],
        "unhandled_tickets": Ticket.objects.filter(status=Ticket.NEW, handler=None).select_related(
            "reporter", "department", "location", "equipment__category",
        ),
        "equipment_statuses": Equipment.STATUSES,
        "equipment_per_location": per_location,
        "equipment_totals": [sum(column) for column in zip(*(counts for _, counts in per_location))],
        "deactivated_holders_equipment": Equipment.objects.filter(
            assigned_to__is_active=False
        ).select_related("category", "assigned_to"),
        "latest_events": latest_events(),
    }


def in_service(counts):
    """Sum the counts of every equipment status except Kassert; counts follow Equipment.STATUSES."""
    return sum(n for (status, _), n in zip(Equipment.STATUSES, counts) if status != Equipment.RETIRED)


VERBS = {
    AuditEntry.CREATED: "opprettet",
    AuditEntry.CHANGED: "endret",
    AuditEntry.ROLE_ADDED: "ga rolle til",
    AuditEntry.ROLE_REMOVED: "fjernet rolle fra",
}
LINKED_MODELS = {
    str(Ticket._meta.verbose_name): "admin:support_ticket_change",
    str(Equipment._meta.verbose_name): "admin:inventory_equipment_change",
}


def latest_events(limit=6):
    """Group the newest log rows into events and return the newest few (ADR 0035). Rows from one actor and action on one object within two seconds form one event, even when other rows come between them. A run of creations or role changes by the system or the import within a minute forms one bulk event. Logins, failed logins and password changes are left out; they stay in the Endringslogg. At most 50 rows per wanted event are read; a bulk event still open at that cap counts its objects as «minst»."""
    password = str(get_user_model()._meta.get_field("password").verbose_name)
    rows = (
        AuditEntry.objects.exclude(action__in=[AuditEntry.LOGIN, AuditEntry.LOGIN_FAILED])
        .exclude(action=AuditEntry.CHANGED, field=password)
        .select_related("actor")
    )
    cap = limit * 50
    fetched = list(rows[:cap])
    groups, open_by_object = [], {}
    for row in fetched:
        who = (row.actor_id, row.actor_label, row.action)
        obj = (row.object_type, row.object_id or row.object_repr)
        group = open_by_object.get((who, obj))
        if group and (group["newest"] - row.timestamp).total_seconds() < 2:
            group["objects"][obj].append(row)
            continue
        if groups and is_same_burst(groups[-1], row, who):
            group = groups[-1]
            group["objects"].setdefault(obj, []).append(row)
        elif len(groups) == limit:
            break
        else:
            group = {"who": who, "newest": row.timestamp, "objects": {obj: [row]}, "truncated": False}
            groups.append(group)
        open_by_object[(who, obj)] = group
    else:
        if groups and len(fetched) == cap and len(groups[-1]["objects"]) > 1:
            groups[-1]["truncated"] = True
    return [describe(list(group["objects"].values()), group["truncated"]) for group in groups]


def is_same_burst(group, row, who):
    """Tell whether a row continues a bulk event: a creation or role change by the system or the import, same action, within a minute of the event's newest row."""
    return (
        row.actor_id is None
        and row.action != AuditEntry.CHANGED
        and who == group["who"]
        and (group["newest"] - row.timestamp).total_seconds() < 60
    )


def describe(objects, truncated=False):
    """Turn one event, a list of objects each with its log rows newest first, into what the overview shows: when, who, the verb, the object or a count of objects, a detail line, and the admin page of a single ticket or piece of equipment."""
    first = objects[0][0]
    event = {
        "timestamp": first.timestamp,
        "actor": first.actor.display_name() if first.actor else first.actor_label,
        "action": VERBS.get(first.action, first.get_action_display()),
        "object": first.object_repr,
        "details": [],
        "url": "",
    }
    if len(objects) > 1:
        event["object"] = ("minst " if truncated else "") + count_objects(objects)
        names = [rows[0].object_repr for rows in objects]
        event["details"] = [", ".join(names[:4]) + (f" og {len(names) - 4} til" if len(names) > 4 else "")]
        return event
    rows = objects[0]
    if first.action == AuditEntry.CHANGED:
        event["details"] = [f"{row.field}: {row.old_value or '–'} → {row.new_value or '–'}" for row in reversed(rows)]
    elif first.action in (AuditEntry.ROLE_ADDED, AuditEntry.ROLE_REMOVED):
        event["details"] = [row.new_value or row.old_value for row in rows]
    elif first.object_type == str(Ticket._meta.verbose_name):
        description = str(Ticket._meta.get_field("description").verbose_name)
        event["details"] = [row.new_value for row in rows if row.field == description]
    if first.object_type in LINKED_MODELS and first.object_id:
        event["url"] = reverse(LINKED_MODELS[first.object_type], args=[first.object_id])
    return event


def count_objects(objects):
    """Name a bulk event's objects by type with counts, such as «8 utstyr og 5 kategorier»."""
    plurals = {str(m._meta.verbose_name): str(m._meta.verbose_name_plural) for m in apps.get_models()}
    counts = Counter(rows[0].object_type for rows in objects)
    parts = [f"{n} {plurals.get(kind, kind) if n > 1 else kind}" for kind, n in counts.items()]
    return " og ".join([", ".join(parts[:-1]), parts[-1]]) if len(parts) > 1 else parts[0]
