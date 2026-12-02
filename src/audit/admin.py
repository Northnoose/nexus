"""Read-only admin for the change log: nobody may add, change or delete entries, not even the superuser (ADR 0012)."""
from django.contrib import admin

from audit.models import AuditEntry


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    list_display = [
        "timestamp", "performed_by", "action", "object_type", "object_repr",
        "field", "old_value", "new_value",
    ]
    list_filter = ["action", "object_type"]
    search_fields = ["object_repr", "field", "old_value", "new_value", "actor__username"]

    @admin.display(description="utfører")
    def performed_by(self, entry):
        """Show the user, or «system» or «import»."""
        return entry.performed_by

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
