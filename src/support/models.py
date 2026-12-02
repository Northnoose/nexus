"""Ticket with the fields from ADR 0017 and 0018 and the four statuses from ADR 0016."""
from django.conf import settings
from django.db import models

from accounts.models import Department, Location
from accounts.roles import IT
from inventory.models import Equipment


class Ticket(models.Model):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WAITING = "waiting"
    RESOLVED = "resolved"
    STATUSES = [
        (NEW, "Ny"),
        (IN_PROGRESS, "Under behandling"),
        (WAITING, "Venter på melder"),
        (RESOLVED, "Løst"),
    ]
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    PRIORITIES = [(LOW, "Lav"), (NORMAL, "Normal"), (HIGH, "Høy")]

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="tickets", verbose_name="melder",
    )
    created = models.DateTimeField("opprettet", auto_now_add=True)
    description = models.TextField("beskrivelse")
    equipment = models.ForeignKey(
        Equipment, models.PROTECT, null=True, blank=True, related_name="tickets", verbose_name="utstyr",
    )
    department = models.ForeignKey(
        Department, models.PROTECT, null=True, blank=True, verbose_name="avdeling",
    )
    location = models.ForeignKey(Location, models.PROTECT, null=True, blank=True, verbose_name="lokasjon")
    status = models.CharField("status", max_length=20, choices=STATUSES, default=NEW)
    priority = models.CharField("prioritet", max_length=10, choices=PRIORITIES, default=NORMAL)
    handler = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, null=True, blank=True,
        related_name="handled_tickets", limit_choices_to={"groups__name": IT}, verbose_name="behandler",
    )
    resolution = models.TextField("løsning", blank=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "henvendelse"
        verbose_name_plural = "henvendelser"

    def __str__(self):
        return f"Henvendelse #{self.pk}"

    def save(self, *args, **kwargs):
        """Copy the reporter's department and location on creation, so later moves leave the ticket where it was reported (spec: Henvendelser)."""
        if self._state.adding:
            self.department = self.reporter.department
            self.location = self.reporter.location
        super().save(*args, **kwargs)
