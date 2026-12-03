"""Admin for categories and equipment: search, filters with Kassert hidden by default, the history from the change log, and no deletion (ADR 0003, 0008, 0011)."""
from django.contrib import admin
from django.contrib.auth import get_user_model

from accounts.admin import NoDeleteAdmin
from accounts.admin_people import name_people
from accounts.models import Department
from accounts.roles import in_own_department, is_department_scoped
from audit.models import AuditEntry
from inventory.models import Category, Equipment
from support.templatetags.nexus_ui import equipment_status, render_badge

ALL = "all"
MANAGER_STATUSES = [Equipment.AVAILABLE, Equipment.IN_USE]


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
        return queryset.of_department(self.value())


@admin.register(Category)
class CategoryAdmin(NoDeleteAdmin):
    search_fields = ["name"]


@admin.register(Equipment)
class EquipmentAdmin(NoDeleteAdmin):
    list_display = [
        "__str__", "category", "status_badge", "location", "holder",
        "responsible_department", "serial_number",
    ]
    list_select_related = ["category", "location", "assigned_to", "responsible_department"]
    list_filter = ["category", StatusFilter, "location", DepartmentFilter]
    search_fields = [
        "serial_number", "legacy_id", "note",
        "assigned_to__username", "assigned_to__first_name", "assigned_to__last_name",
    ]

    @admin.display(description="tildelt", ordering="assigned_to__first_name")
    def holder(self, equipment):
        return equipment.assigned_to.display_name() if equipment.assigned_to else "–"

    @admin.display(description="status", ordering="status")
    def status_badge(self, equipment):
        return render_badge(equipment_status(equipment))

    def get_list_filter(self, request):
        """Leave out the department filter for Avdelingsleder, who only ever sees their own department (ADR 0014)."""
        if is_department_scoped(request.user):
            return [f for f in self.list_filter if f is not DepartmentFilter]
        return self.list_filter

    def get_queryset(self, request):
        """Show Avdelingsleder only the department's equipment (ADR 0014)."""
        queryset = super().get_queryset(request)
        if is_department_scoped(request.user):
            return queryset.of_department(request.user.department_id)
        return queryset

    def get_readonly_fields(self, request, obj=None):
        """Leave Avdelingsleder only who holds the equipment, where it is, and its status."""
        if is_department_scoped(request.user):
            return ["category", "responsible_department", "serial_number", "note", "legacy_id"]
        return super().get_readonly_fields(request, obj)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Let Avdelingsleder hand equipment only to the department's active users."""
        if db_field.name == "assigned_to" and is_department_scoped(request.user):
            kwargs["queryset"] = in_own_department(
                request.user, get_user_model().objects.filter(is_active=True), "department"
            )
        formfield = super().formfield_for_foreignkey(db_field, request, **kwargs)
        return name_people(formfield) if db_field.name == "assigned_to" else formfield

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        """Offer Avdelingsleder only Tilgjengelig and I bruk; repair and retirement stay with IT."""
        if db_field.name == "status" and is_department_scoped(request.user):
            kwargs["choices"] = [c for c in Equipment.STATUSES if c[0] in MANAGER_STATUSES]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def has_change_permission(self, request, obj=None):
        """Let Avdelingsleder change equipment only while it is Tilgjengelig or I bruk."""
        if obj is not None and is_department_scoped(request.user) and obj.status not in MANAGER_STATUSES:
            return False
        return super().has_change_permission(request, obj)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        """Show the equipment's log entries as its history to everyone who can open the page (ADR 0011)."""
        history = AuditEntry.objects.filter(
            object_type=Equipment._meta.verbose_name, object_id=str(object_id)
        ).select_related("actor")
        return super().change_view(
            request, object_id, form_url, {**(extra_context or {}), "history": history}
        )
