"""The status legend (tegnforklaring): one ink and one symbol per ticket status, priority and equipment status, shared by every page that shows a status."""
from django import template
from django.template.loader import render_to_string

from inventory.models import Equipment
from support.models import Ticket

register = template.Library()

TICKET_STATUS = {
    Ticket.NEW: ("blue", "s-new"),
    Ticket.IN_PROGRESS: ("blue", "s-progress"),
    Ticket.WAITING: ("amber", "s-waiting"),
    Ticket.RESOLVED: ("green", "s-resolved"),
}
PRIORITY = {
    Ticket.LOW: ("grey", "p-low"),
    Ticket.NORMAL: ("", ""),
    Ticket.HIGH: ("red", "p-high"),
}
EQUIPMENT_STATUS = {
    Equipment.AVAILABLE: ("green", "q-available"),
    Equipment.IN_USE: ("blue", "q-inuse"),
    Equipment.IN_REPAIR: ("amber", "q-repair"),
    Equipment.RETIRED: ("grey", "q-retired"),
}


@register.inclusion_tag("_badge.html")
def ticket_status(ticket):
    """Show a ticket's status as a badge with its legend symbol."""
    ink, symbol = TICKET_STATUS[ticket.status]
    return {"ink": ink, "symbol": symbol, "label": ticket.get_status_display(), "badge": True}


@register.inclusion_tag("_badge.html")
def priority(ticket):
    """Show a ticket's priority; Normal stays plain text, Høy and Lav get their symbol."""
    ink, symbol = PRIORITY[ticket.priority]
    return {"ink": ink, "symbol": symbol, "label": ticket.get_priority_display(), "badge": False}


@register.inclusion_tag("_badge.html")
def equipment_status(equipment):
    """Show an equipment's status as a badge with its legend symbol."""
    ink, symbol = EQUIPMENT_STATUS[equipment.status]
    return {"ink": ink, "symbol": symbol, "label": equipment.get_status_display(), "badge": True}


@register.inclusion_tag("_symbol.html")
def legend_symbol(kind, value):
    """Draw only the legend symbol for a ticket status (kind "ticket") or an equipment status (kind "equipment")."""
    ink, symbol = (TICKET_STATUS if kind == "ticket" else EQUIPMENT_STATUS)[value]
    return {"ink": ink, "symbol": symbol}


def render_badge(context):
    """Render a legend badge outside a template, for admin list columns."""
    return render_to_string("_badge.html", context)
