"""The custom user model with department, location, job title, end date and the groups named roles (GLOSSARY: Rolle), plus Department and Location."""
from django.contrib.auth.models import AbstractUser, Group
from django.db import models
from django.utils import timezone


class Department(models.Model):
    name = models.CharField("navn", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "avdeling"
        verbose_name_plural = "avdelinger"

    def __str__(self):
        return self.name


class Location(models.Model):
    name = models.CharField("navn", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "lokasjon"
        verbose_name_plural = "lokasjoner"

    def __str__(self):
        return self.name


class User(AbstractUser):
    department = models.ForeignKey(
        Department, models.PROTECT, null=True, blank=True, verbose_name="avdeling"
    )
    location = models.ForeignKey(
        Location, models.PROTECT, null=True, blank=True, verbose_name="lokasjon"
    )
    job_title = models.CharField("stillingstittel", max_length=100, blank=True)
    end_date = models.DateField("sluttdato", null=True, blank=True)
    groups = models.ManyToManyField(
        Group, blank=True, related_name="user_set", related_query_name="user", verbose_name="roller",
        help_text="Rollene til brukeren. Alle brukere har rollen Ansatt.",
    )

    class Meta(AbstractUser.Meta):
        verbose_name = "bruker"
        verbose_name_plural = "brukere"

    def display_name(self):
        """The full name, or the username when no name is set."""
        return self.get_full_name() or self.username

    def role_names(self):
        """The names of the user's roles."""
        return set(self.groups.values_list("name", flat=True))

    def save(self, *args, **kwargs):
        """Date a deactivation today when no end date was given (ADR 0013)."""
        if not self.is_active and self.end_date is None:
            self.end_date = timezone.localdate()
        super().save(*args, **kwargs)
