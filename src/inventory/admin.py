"""Admin for categories and equipment: search, filters with Kassert hidden by default, the history from the change log, and no deletion (ADR 0003, 0008, 0011)."""
from django.contrib import admin
from django.db.models import Q

from accounts.models import Department
from audit.models import AuditEntry
from inventory.models import Category, Equipment

ALL = "all"


class StatusFilter(admin.SimpleListFilter):
    """Filter on status; with no choice made, Kassert is left out (ADR 0003)."""

    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [*Equipment.STATUSES, (ALL, "Alle, også kassert")]

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset.exclude(status=Equipment.RETIRED)
        if self.value() == ALL:
            return queryset
        return queryset.filter(status=self.value())

    def choices(self, changelist):
        """Name the default choice for what it shows: everything but Kassert."""
        default, *rest = super().choices(changelist)
        return [{**default, "display": "Alle unntatt kassert"}, *rest]


class DepartmentFilter(admin.SimpleListFilter):
    """The department's equipment: assigned to its people, or with it as responsible department (ADR 0014)."""

    title = "avdeling"
    parameter_name = "department"

    def lookups(self, request, model_admin):
        return [(d.pk, d.name) for d in Department.objects.all()]

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset
        return queryset.filter(
            Q(assigned_to__department=self.value()) | Q(responsible_department=self.value())
        )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ["name"]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = [
        "__str__", "category", "status", "location", "assigned_to",
        "responsible_department", "serial_number", "legacy_id",
    ]
    list_filter = ["category", StatusFilter, "location", DepartmentFilter]
    search_fields = [
        "serial_number", "legacy_id", "note",
        "assigned_to__username", "assigned_to__first_name", "assigned_to__last_name",
    ]

    def change_view(self, request, object_id, form_url="", extra_context=None):
        """Show the equipment's log entries as its history to everyone who can open the page (ADR 0011)."""
        history = AuditEntry.objects.filter(
            object_type=Equipment._meta.verbose_name, object_id=str(object_id)
        ).select_related("actor")
        return super().change_view(
            request, object_id, form_url, {**(extra_context or {}), "history": history}
        )

    def has_delete_permission(self, request, obj=None):
        return False
