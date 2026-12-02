"""Admin for users, departments and locations: IT creates, changes and deactivates; nobody deletes (ADR 0003, 0015)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group

from accounts.models import Department, Location, User
from accounts.roles import ADMIN_ROLES, EMPLOYEE, in_own_department, is_department_scoped


class NoDeleteAdmin(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        """Refuse deletion for everyone, the superuser too (ADR 0003)."""
        return False


@admin.register(User)
class UserAdmin(NoDeleteAdmin, DjangoUserAdmin):
    list_display = ["username", "first_name", "last_name", "department", "location", "is_active"]
    list_filter = ["is_active", "department", "location", "groups"]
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
        """Leave the department out of Avdelingsleder's add form; the new user joins the manager's department."""
        fieldsets = super().get_fieldsets(request, obj)
        if obj is None and is_department_scoped(request.user):
            return [(name, {**opts, "fields": [f for f in opts["fields"] if f != "department"]})
                    for name, opts in fieldsets]
        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        """Let Avdelingsleder change only name, location, job title, end date and whether the user is active."""
        readonly = super().get_readonly_fields(request, obj)
        if obj is not None and is_department_scoped(request.user):
            return [*readonly, "username", "email", "department", "groups"]
        return readonly

    def save_model(self, request, obj, form, change):
        """Put a user Avdelingsleder creates in the manager's own department (ADR 0014)."""
        if not change and is_department_scoped(request.user):
            obj.department = request.user.department
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        """Let only a superuser change a superuser, and Avdelingsleder only users who are just Ansatt, so neither can take over an account with more access."""
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
            return False
        if obj is not None and is_department_scoped(request.user) and obj.groups.exclude(name=EMPLOYEE).exists():
            return False
        return super().has_change_permission(request, obj)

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
