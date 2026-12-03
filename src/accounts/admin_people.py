"""Admin pieces that name users by full name in list columns, filters and choice lists, while User.__str__ and the change log keep the username."""
from django.contrib import admin


class PersonFilter(admin.RelatedFieldListFilter):
    """A filter on a user field whose choices read as full names."""

    def field_choices(self, field, request, model_admin):
        users = field.related_model._default_manager.complex_filter(field.get_limit_choices_to())
        return [(user.pk, user.display_name()) for user in users.order_by("first_name", "last_name", "username")]


class ActingPersonFilter(admin.RelatedOnlyFieldListFilter):
    """A filter on a user field that offers only the users present in the list, by full name."""

    def field_choices(self, field, request, model_admin):
        pks = model_admin.get_queryset(request).distinct().values_list(f"{field.name}__pk", flat=True)
        users = field.related_model._default_manager.filter(pk__in=pks)
        return [(user.pk, user.display_name()) for user in users.order_by("first_name", "last_name", "username")]


def name_people(formfield):
    """Make a user choice field list users by full name."""
    if formfield is not None and hasattr(formfield, "label_from_instance"):
        formfield.label_from_instance = lambda user: user.display_name()
    return formfield
