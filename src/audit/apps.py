"""App config for audit: connects the signals that write the change log for every audited model."""
from django.apps import AppConfig, apps
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.db.models.signals import m2m_changed, post_save, pre_save

AUDITED_MODELS = [
    "accounts.User", "accounts.Department", "accounts.Location",
    "inventory.Category", "inventory.Equipment", "support.Ticket", "support.Comment",
]


class AuditConfig(AppConfig):
    name = "audit"
    verbose_name = "Endringslogg"

    def ready(self):
        """Connect save, role and login signals to the log writers."""
        from audit import signals

        for label in AUDITED_MODELS:
            model = apps.get_model(label)
            pre_save.connect(signals.remember_old_values, sender=model, dispatch_uid=f"audit.pre.{label}")
            post_save.connect(signals.log_save, sender=model, dispatch_uid=f"audit.post.{label}")
        m2m_changed.connect(
            signals.log_role_change, sender=apps.get_model("accounts.User").groups.through,
            dispatch_uid="audit.roles",
        )
        user_logged_in.connect(signals.log_login, dispatch_uid="audit.login")
        user_login_failed.connect(signals.log_login_failed, dispatch_uid="audit.login_failed")
