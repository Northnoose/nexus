"""Admin for tickets: IT sets handler, priority, equipment, resolution and status, writes comments, and nobody deletes (ADR 0003, 0016, 0018)."""
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils.text import Truncator

from accounts.admin import NoDeleteAdmin
from accounts.admin_people import PersonFilter, name_people
from accounts.roles import IT, in_own_department, is_department_scoped
from inventory.models import Equipment
from support.models import Comment, Ticket
from support.templatetags.nexus_ui import priority, render_badge, ticket_status

OPEN = "open"


def tickets(n):
    """Count tickets in Norwegian: «1 henvendelse», «3 henvendelser»."""
    return f"{n} henvendelse" if n == 1 else f"{n} henvendelser"


class StatusFilter(admin.SimpleListFilter):
    """Filter on status, with «Åpne» for everything not yet resolved."""

    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [(OPEN, "Åpne"), *Ticket.STATUSES]

    def queryset(self, request, queryset):
        if self.value() == OPEN:
            return queryset.exclude(status=Ticket.RESOLVED)
        if self.value():
            return queryset.filter(status=self.value())
        return queryset


class CommentInline(admin.StackedInline):
    """The one comment thread the reporter also sees; comments are added, never changed or deleted."""

    model = Comment
    fields = ["text", "author", "created"]
    readonly_fields = ["author", "created"]
    extra = 1

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Ticket)
class TicketAdmin(NoDeleteAdmin):
    list_display = ["number", "summary", "status_badge", "priority_badge", "reporter_name", "handler_name", "created"]
    list_display_links = ["number", "summary"]
    list_filter = [StatusFilter, "priority", ("handler", PersonFilter), "department", "location"]
    list_select_related = ["reporter", "handler"]
    actions = ["assign_to_me", "set_in_progress"]
    search_fields = ["description", "reporter__username", "reporter__first_name", "reporter__last_name"]
    fields = [
        "reporter", "created", "description", "department", "location",
        "equipment", "status", "priority", "handler", "resolution",
    ]
    inlines = [CommentInline]

    @admin.display(description="nr.", ordering="pk")
    def number(self, ticket):
        return f"#{ticket.pk}"

    @admin.display(description="beskrivelse")
    def summary(self, ticket):
        return Truncator(ticket.description).chars(60)

    @admin.display(description="status", ordering="status")
    def status_badge(self, ticket):
        return render_badge(ticket_status(ticket))

    @admin.display(description="prioritet", ordering="priority")
    def priority_badge(self, ticket):
        return render_badge(priority(ticket))

    @admin.display(description="melder", ordering="reporter__first_name")
    def reporter_name(self, ticket):
        return ticket.reporter.display_name()

    @admin.display(description="behandler", ordering="handler__first_name")
    def handler_name(self, ticket):
        return ticket.handler.display_name() if ticket.handler else "–"

    @admin.action(description="Tildel meg", permissions=["change"])
    def assign_to_me(self, request, queryset):
        """Make the acting IT user the handler, saving each ticket so the change log records it (ADR 0012)."""
        if IT not in request.user.role_names():
            self.message_user(request, "Bare brukere med rollen IT kan være behandler.", messages.ERROR)
            return
        for ticket in queryset:
            ticket.handler = request.user
            ticket.save()
        self.message_user(request, f"Du er behandler for {tickets(len(queryset))}.")

    @admin.action(description="Sett til Under behandling", permissions=["change"])
    def set_in_progress(self, request, queryset):
        """Move the chosen tickets to Under behandling, saving each one so the status rules and the change log apply (ADR 0016)."""
        moved = 0
        for ticket in queryset:
            ticket.status = Ticket.IN_PROGRESS
            try:
                ticket.full_clean()
            except ValidationError as error:
                self.message_user(request, f"{ticket}: {' '.join(error.messages)}", messages.ERROR)
                continue
            ticket.save()
            moved += 1
        self.message_user(request, f"{tickets(moved).capitalize()} er satt til Under behandling.")

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Leave out the add, change and view icons beside Behandler and Utstyr; IT picks from the list here and edits users and equipment on their own pages."""
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "handler":
            name_people(formfield)
        if db_field.name in ("handler", "equipment") and formfield is not None:
            widget = formfield.widget
            widget.can_add_related = widget.can_change_related = widget.can_view_related = False
        return formfield

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Load each equipment option's category in the same query, since its name includes the category."""
        if db_field.name == "equipment":
            kwargs["queryset"] = Equipment.objects.select_related("category")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_queryset(self, request):
        """Show Avdelingsleder only the tickets reported from their department, by the copy taken at reporting (ADR 0014)."""
        queryset = super().get_queryset(request)
        if is_department_scoped(request.user):
            return in_own_department(request.user, queryset, "department")
        return queryset

    def get_readonly_fields(self, request, obj=None):
        """Department and location are copied from the reporter; once filed, reporter and description stay as reported."""
        if obj is None:
            return ["created", "department", "location"]
        return ["reporter", "created", "description", "department", "location"]

    def save_formset(self, request, form, formset, change):
        """Sign each new comment with the user who wrote it, and let a comment from the reporter move the ticket on."""
        comments = formset.save(commit=False)
        for comment in comments:
            comment.author = request.user
            comment.save()
        if comments:
            form.instance.commented_by(request.user)
