"""Admin for users: Django's user admin plus the organisation fields; nobody may delete a user (ADR 0003)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import User


@admin.register(User)
class NexusUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Organisasjon", {"fields": ["department", "location", "job_title", "end_date"]}),
    )

    def has_delete_permission(self, request, obj=None):
        return False
