"""Category and Equipment with the fields from ADR 0009 and the status rules from ADR 0010."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from accounts.models import Department, Location


class Category(models.Model):
    name = models.CharField("navn", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "kategori"
        verbose_name_plural = "kategorier"

    def __str__(self):
        return self.name


class EquipmentQuerySet(models.QuerySet):
    def of_department(self, department_id):
        """The department's equipment: assigned to its people, or with it as responsible department; no department has none (ADR 0014)."""
        if department_id is None:
            return self.none()
        return self.filter(Q(assigned_to__department=department_id) | Q(responsible_department=department_id))


class Equipment(models.Model):
    AVAILABLE = "available"
    IN_USE = "in_use"
    IN_REPAIR = "in_repair"
    RETIRED = "retired"
    STATUSES = [
        (AVAILABLE, "Tilgjengelig"),
        (IN_USE, "I bruk"),
        (IN_REPAIR, "Til reparasjon"),
        (RETIRED, "Kassert"),
    ]

    category = models.ForeignKey(Category, models.PROTECT, verbose_name="kategori")
    location = models.ForeignKey(Location, models.PROTECT, verbose_name="lokasjon")
    status = models.CharField("status", max_length=20, choices=STATUSES, default=AVAILABLE)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, null=True, blank=True,
        related_name="equipment", verbose_name="tildelt",
    )
    responsible_department = models.ForeignKey(
        Department, models.PROTECT, null=True, blank=True, verbose_name="ansvarlig avdeling",
    )
    serial_number = models.CharField("serienummer", max_length=100, blank=True)
    note = models.TextField("merknad", blank=True)
    legacy_id = models.IntegerField("gammel ID", null=True, blank=True)

    objects = EquipmentQuerySet.as_manager()

    class Meta:
        ordering = ["pk"]
        verbose_name = "utstyr"
        verbose_name_plural = "utstyr"

    def __str__(self):
        return f"{self.category} #{self.pk}"

    def clean(self):
        """Enforce ADR 0010 on every way in: who may hold equipment in each status, and that Kassert is final."""
        assigned = self.assigned_to_id is not None
        if self.pk and self.status != self.RETIRED and Equipment.objects.filter(
            pk=self.pk, status=self.RETIRED
        ).exists():
            raise ValidationError({"status": "Kassert utstyr kan ikke få en annen status."})
        if self.status == self.AVAILABLE and assigned:
            raise ValidationError({"assigned_to": "Tilgjengelig utstyr kan ikke være tildelt noen."})
        if self.status == self.RETIRED and assigned:
            raise ValidationError({"assigned_to": "Kassert utstyr kan ikke være tildelt noen."})
        if self.status == self.IN_USE and not assigned and self.responsible_department_id is None:
            raise ValidationError(
                "Utstyr i bruk må ha en tildelt person eller en ansvarlig avdeling."
            )
