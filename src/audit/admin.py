"""Read-only admin for the change log: nobody may add, change or delete entries, not even the superuser (ADR 0012)."""
from django.contrib import admin

from accounts.admin import NoDeleteAdmin
from accounts.admin_people import ActingPersonFilter
from audit.models import AuditEntry


@admin.register(AuditEntry)
class AuditEntryAdmin(NoDeleteAdmin):
    list_display = [
        "timestamp", "performed_by", "action", "object_type", "object_repr",
        "field", "old_value", "new_value",
    ]
    list_filter = ["action", "object_type", ("actor", ActingPersonFilter)]
    date_hierarchy = "timestamp"
    list_per_page = 50
    list_select_related = ["actor"]
    search_fields = ["object_repr", "field", "old_value", "new_value", "actor__username"]

    @admin.display(description="utfører")
    def performed_by(self, entry):
        """Show the user by full name, or «system» or «import»; the stored row keeps the username."""
        return entry.actor.display_name() if entry.actor else entry.actor_label

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
