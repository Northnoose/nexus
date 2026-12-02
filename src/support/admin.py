"""Admin for tickets: IT sets handler, priority, equipment, resolution and status, writes comments, and nobody deletes (ADR 0003, 0016, 0018)."""
from django.contrib import admin

from accounts.admin import NoDeleteAdmin
from accounts.roles import in_own_department, is_department_scoped
from support.models import Comment, Ticket


class CommentInline(admin.TabularInline):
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
    list_display = ["__str__", "description", "status", "priority", "handler", "reporter", "department", "location", "created"]
    list_filter = ["status", "priority", "handler", "department", "location"]
    search_fields = ["description", "reporter__username", "reporter__first_name", "reporter__last_name"]
    fields = [
        "reporter", "created", "description", "department", "location",
        "equipment", "status", "priority", "handler", "resolution",
    ]
    inlines = [CommentInline]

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
