"""Ticket with the fields from ADR 0017 and 0018, the four statuses and their rules from ADR 0016, and the comment thread."""
from django.conf import settings
from django.core.exceptions import ValidationError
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

    def clean(self):
        """The status rules every path goes through: never back to Ny, and Løst only with a resolution (ADR 0016, 0018)."""
        stored = Ticket.objects.filter(pk=self.pk).values_list("status", flat=True).first()
        if self.status == self.NEW and stored not in (None, self.NEW):
            raise ValidationError({"status": "En henvendelse kan ikke settes tilbake til Ny."})
        if self.status == self.RESOLVED and not self.resolution.strip():
            raise ValidationError({"resolution": "Fyll ut løsningen før henvendelsen settes til Løst."})

    def save(self, *args, **kwargs):
        """Copy the reporter's department and location on creation, so later moves leave the ticket where it was reported (spec: Henvendelser)."""
        if self._state.adding:
            self.department = self.reporter.department
            self.location = self.reporter.location
        super().save(*args, **kwargs)

    def reopen(self):
        """Let the reporter reopen a resolved ticket, which then goes to Under behandling; any other status stays (ADR 0016)."""
        if self.status == self.RESOLVED:
            self.status = self.IN_PROGRESS
            self.save()


class Comment(models.Model):
    ticket = models.ForeignKey(Ticket, models.PROTECT, related_name="comments", verbose_name="henvendelse")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, verbose_name="forfatter")
    text = models.TextField("tekst")
    created = models.DateTimeField("tidspunkt", auto_now_add=True)

    class Meta:
        ordering = ["created", "pk"]
        verbose_name = "kommentar"
        verbose_name_plural = "kommentarer"

    def __str__(self):
        return f"Kommentar #{self.pk} på {self.ticket}"

    def save(self, *args, **kwargs):
        """A new comment from the reporter on a ticket waiting for them moves it to Under behandling (ADR 0016)."""
        adding = self._state.adding
        super().save(*args, **kwargs)
        if adding and self.author_id == self.ticket.reporter_id and self.ticket.status == Ticket.WAITING:
            self.ticket.status = Ticket.IN_PROGRESS
            self.ticket.save()
