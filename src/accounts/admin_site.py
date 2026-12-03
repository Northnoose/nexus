"""The Nexus admin site: the role, not is_staff, decides who gets in (ADR 0008)."""
from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator


class NexusAdminSite(AdminSite):
    site_header = "Nexus – administrasjon"
    site_title = "Nexus"
    index_title = "Administrasjon"

    def has_permission(self, request):
        """Let in active users with the role Avdelingsleder, IT or Ledelse, and the superuser."""
        from accounts.roles import has_admin_access

        return has_admin_access(request.user)

    def password_change(self, request, extra_context=None):
        """Send the admin's password link to the one password page everyone uses (ADR 0031)."""
        return redirect("password_change")

    @method_decorator(login_not_required)
    def login(self, request, extra_context=None):
        """Replace the admin login page: send anonymous users to the one login page, admit the admin roles, refuse the rest."""
        from django.contrib.auth.views import redirect_to_login

        if not request.user.is_authenticated:
            return redirect_to_login(request.GET.get(REDIRECT_FIELD_NAME, reverse("admin:index")))
        if self.has_permission(request):
            return redirect("admin:index")
        raise PermissionDenied


class NexusAdminConfig(AdminConfig):
    default_site = "accounts.admin_site.NexusAdminSite"
