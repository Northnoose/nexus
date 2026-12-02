"""The custom user model with department, location, job title and end date, plus Department and Location."""
from django.contrib.auth.models import AbstractUser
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

    class Meta(AbstractUser.Meta):
        verbose_name = "bruker"
        verbose_name_plural = "brukere"

    def save(self, *args, **kwargs):
        """Date a deactivation today when no end date was given (ADR 0013)."""
        if not self.is_active and self.end_date is None:
            self.end_date = timezone.localdate()
        super().save(*args, **kwargs)
