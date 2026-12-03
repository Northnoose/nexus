"""The sign-in and own-password forms, with Norwegian copy and labels without Django's trailing colon."""
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        """Drop the colon after labels, and drop autofocus after a failed attempt so screen readers start at the error."""
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        if self.is_bound:
            self.fields["username"].widget.attrs.pop("autofocus", None)


class PasswordForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        """Drop the colon after labels and explain the confirmation field in plain words."""
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        self.fields["new_password2"].help_text = "Skriv det nye passordet en gang til."
