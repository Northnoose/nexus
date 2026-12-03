"""Changing one's own password (ADR 0031)."""
from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy

from accounts.forms import PasswordForm


class PasswordChange(SuccessMessageMixin, PasswordChangeView):
    """Show the password form; on success, return to the overview with a confirmation instead of a separate done page."""
    form_class = PasswordForm
    template_name = "password-change.html"
    success_url = reverse_lazy("overview")
    success_message = "Passordet er byttet."
