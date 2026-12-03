"""The audit entry: one row per changed field, role change, login or failed login (ADR 0002, 0012)."""
from django.conf import settings
from django.db import models


class AuditEntry(models.Model):
    CREATED = "created"
    CHANGED = "changed"
    LOGIN = "login"
    LOGIN_FAILED = "login_failed"
    ROLE_ADDED = "role_added"
    ROLE_REMOVED = "role_removed"
    ACTIONS = [
        (CREATED, "opprettet"),
        (CHANGED, "endret"),
        (LOGIN, "innlogging"),
        (LOGIN_FAILED, "mislykket innlogging"),
        (ROLE_ADDED, "rolle lagt til"),
        (ROLE_REMOVED, "rolle fjernet"),
    ]

    timestamp = models.DateTimeField("tidspunkt", auto_now_add=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name="utfører",
    )
    actor_label = models.CharField("merkelapp for utfører", max_length=20, blank=True)
    action = models.CharField("handling", max_length=20, choices=ACTIONS)
    object_type = models.CharField("objekttype", max_length=100)
    object_id = models.CharField("objekt-ID", max_length=50, blank=True)
    object_repr = models.CharField("objekt", max_length=200)
    field = models.CharField("felt", max_length=100, blank=True)
    old_value = models.TextField("gammel verdi", blank=True)
    new_value = models.TextField("ny verdi", blank=True)

    class Meta:
        ordering = ["-timestamp", "-id"]
        indexes = [
            models.Index(fields=["-timestamp", "-id"], name="audit_newest_first"),
            models.Index(fields=["object_type", "object_id"], name="audit_object_history"),
        ]
        verbose_name = "loggpost"
        verbose_name_plural = "loggposter"

    def __str__(self):
        return f"{self.get_action_display()}: {self.object_repr}"

    @property
    def performed_by(self):
        """The user who acted, or the label «system» or «import»."""
        return str(self.actor) if self.actor else self.actor_label
