"""Project-level views."""
from django.shortcuts import render

from support.models import Ticket


def overview(request):
    """Render the overview every user gets: the report button, their open tickets and their equipment (ADR 0019)."""
    return render(request, "overview.html", {
        "open_tickets": request.user.tickets.exclude(status=Ticket.RESOLVED),
        "my_equipment": request.user.equipment.select_related("category"),
    })
