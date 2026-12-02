"""Admin for users, departments and locations: IT creates, changes and deactivates; nobody deletes (ADR 0003, 0015)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group

from accounts.models import Department, Location, User
from accounts.roles import ADMIN_ROLES, EMPLOYEE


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

    def has_change_permission(self, request, obj=None):
        """Let only a superuser change a superuser or set their password, so IT cannot take the account over."""
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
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
