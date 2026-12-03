"""Admin for users, departments and locations: IT creates, changes and deactivates; nobody deletes (ADR 0003, 0015). Roles are defined in code, so the admin has no page for them (ADR 0005)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError

from accounts.models import Department, Location, User
from accounts.roles import (
    ADMIN_ROLES, DEPARTMENT_MANAGER, EMPLOYEE, IT, MANAGEMENT, in_own_department, is_department_scoped,
)

admin.site.unregister(Group)


class NoDeleteAdmin(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        """Refuse deletion for everyone, the superuser too (ADR 0003)."""
        return False


class ActiveFilter(admin.SimpleListFilter):
    """Filter on whether the user is active; with no choice made, deactivated users are left out (ADR 0003)."""

    title = "aktiv"
    parameter_name = "active"

    def lookups(self, request, model_admin):
        return [("no", "Deaktiverte"), ("all", "Alle, også deaktiverte")]

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset.filter(is_active=True)
        if self.value() == "no":
            return queryset.filter(is_active=False)
        return queryset

    def choices(self, changelist):
        """Name the default choice for what it shows: the active users."""
        default, *rest = super().choices(changelist)
        return [{**default, "display": "Aktive"}, *rest]


class RoleFilter(admin.RelatedFieldListFilter):
    """Filter on role, titled in the singular like the other filters."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title = "rolle"


class NexusUserChangeForm(UserChangeForm):
    def clean_groups(self):
        """Refuse Avdelingsleder together with Ledelse unless IT is also given: without IT, the manager's write access would reach the whole organisation, or Ledelse's read access would stop at the department (ADR 0033)."""
        groups = self.cleaned_data["groups"]
        names = {group.name for group in groups}
        if {DEPARTMENT_MANAGER, MANAGEMENT} <= names and IT not in names:
            raise ValidationError("En bruker kan ikke ha både rollen Avdelingsleder og rollen Ledelse uten også rollen IT.")
        return groups

    def clean(self):
        """Refuse Avdelingsleder without a department unless IT is also given: the manager would see nobody, and the users they create would vanish from their list (ADR 0036)."""
        cleaned = super().clean()
        names = {group.name for group in cleaned.get("groups", [])}
        if DEPARTMENT_MANAGER in names and IT not in names and "department" in cleaned and cleaned["department"] is None:
            self.add_error("department", "En bruker med rollen Avdelingsleder må ha en avdeling.")
        return cleaned


@admin.register(User)
class UserAdmin(NoDeleteAdmin, DjangoUserAdmin):
    form = NexusUserChangeForm
    list_display = ["username", "first_name", "last_name", "department", "location", "is_active"]
    list_filter = [ActiveFilter, "department", "location", ("groups", RoleFilter)]
    fieldsets = [
        (None, {"fields": ["username", "password"]}),
        ("Personalia", {"fields": ["first_name", "last_name", "email", "job_title"]}),
        ("Organisasjon", {"fields": ["department", "location", "end_date"]}),
        ("Tilgang", {"fields": ["is_active", "groups", "last_login", "date_joined"]}),
    ]
    add_fieldsets = [
        (None, {"fields": ["username", "usable_password", "password1", "password2"]}),
        ("Personalia", {"fields": ["first_name", "last_name", "email", "job_title"]}),
        ("Organisasjon", {"fields": ["department", "location"]}),
    ]
    readonly_fields = ["last_login", "date_joined"]

    def get_queryset(self, request):
        """Show Avdelingsleder only the users in their own department (ADR 0014)."""
        queryset = super().get_queryset(request)
        if is_department_scoped(request.user):
            return in_own_department(request.user, queryset, "department")
        return queryset

    def get_fieldsets(self, request, obj=None):
        """Leave the department out of Avdelingsleder's add form, since the new user joins the manager's department, and the password out of their change form, since resets stay with IT."""
        fieldsets = super().get_fieldsets(request, obj)
        if is_department_scoped(request.user):
            hidden = "department" if obj is None else "password"
            return [(name, {**opts, "fields": [f for f in opts["fields"] if f != hidden]})
                    for name, opts in fieldsets]
        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        """Let Avdelingsleder change only name, location and job title, and deactivate (ADR 0014)."""
        readonly = super().get_readonly_fields(request, obj)
        if obj is not None and is_department_scoped(request.user):
            return [*readonly, "username", "email", "department", "end_date", "groups"]
        return readonly

    def save_model(self, request, obj, form, change):
        """Put a user Avdelingsleder creates in the manager's own department (ADR 0014)."""
        if not change and is_department_scoped(request.user):
            obj.department = request.user.department
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        """Let only a superuser change a superuser, and Avdelingsleder only active users who are just Ansatt, so neither can take over an account with more access and reactivation stays with IT."""
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
            return False
        if obj is not None and is_department_scoped(request.user) and (
            not obj.is_active or obj.groups.exclude(name=EMPLOYEE).exists()
        ):
            return False
        return super().has_change_permission(request, obj)

    def user_change_password(self, request, id, form_url=""):
        """Refuse Avdelingsleder every password reset; they set only the start password on the add form (ADR 0014)."""
        if is_department_scoped(request.user):
            raise PermissionDenied
        return super().user_change_password(request, id, form_url)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        """Offer only the roles that come on top of Ansatt (ADR 0005)."""
        if db_field.name == "groups":
            kwargs["queryset"] = Group.objects.filter(name__in=ADMIN_ROLES)
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def save_related(self, request, form, formsets, change):
        """Keep Ansatt in the user's roles whatever was ticked, so every user stays Ansatt."""
        if "groups" in form.cleaned_data:
            form.cleaned_data["groups"] = form.cleaned_data["groups"] | Group.objects.filter(name=EMPLOYEE)
        super().save_related(request, form, formsets, change)


@admin.register(Department, Location)
class OrganisationAdmin(NoDeleteAdmin):
    search_fields = ["name"]
