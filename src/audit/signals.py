"""Signal handlers that write the change log: per-field changes, role changes, logins and failed logins (ADR 0012)."""
from django.contrib.auth import get_user_model

from audit.actor import current_actor
from audit.models import AuditEntry

UNLOGGED_FIELDS = {"last_login"}
HIDDEN_FIELDS = {"password"}
HIDDEN = "(skjult)"


def write_entry(action, obj=None, *, object_type="", object_repr="", field="", old="", new="", actor=None):
    """Write one entry; the actor defaults to whoever is acting now."""
    user, label = (actor, "") if actor else current_actor()
    AuditEntry.objects.create(
        actor=user,
        actor_label=label,
        action=action,
        object_type=object_type or str(obj._meta.verbose_name),
        object_id=str(obj.pk) if obj else "",
        object_repr=object_repr or str(obj),
        field=field,
        old_value=old,
        new_value=new,
    )


def _display(obj, field):
    """The field's value as a person reads it: the related object's name, the choice label, or the plain value."""
    if field.name in HIDDEN_FIELDS:
        return HIDDEN if field.value_from_object(obj) else ""
    if field.is_relation:
        value = getattr(obj, field.name)
    elif field.choices:
        value = obj._get_FIELD_display(field)
    else:
        value = field.value_from_object(obj)
    return "" if value is None else str(value)


def _logged_fields(model):
    """The concrete fields whose changes are logged."""
    return [
        field for field in model._meta.concrete_fields
        if not field.primary_key and field.name not in UNLOGGED_FIELDS
    ]


def remember_old_values(sender, instance, raw, **kwargs):
    """Before a save, read the stored row so post_save can compare field by field."""
    if raw or instance.pk is None:
        return
    instance._audit_old = sender._default_manager.filter(pk=instance.pk).first()


def log_save(sender, instance, created, raw, **kwargs):
    """After a save, log one entry per field that is set on creation or changed afterwards."""
    if raw:
        return
    old = None if created else getattr(instance, "_audit_old", None)
    instance._audit_old = None
    for field in _logged_fields(sender):
        new = _display(instance, field)
        if old is None:
            if new:
                write_entry(AuditEntry.CREATED, instance, field=str(field.verbose_name), new=new)
        elif field.value_from_object(old) != field.value_from_object(instance):
            write_entry(
                AuditEntry.CHANGED, instance, field=str(field.verbose_name),
                old=_display(old, field), new=new,
            )


def log_role_change(sender, instance, action, reverse, model, pk_set, **kwargs):
    """Log each role added to or removed from a user, from either side of the relation."""
    if action == "pre_clear":
        pk_set = set((instance.user_set if reverse else instance.groups).values_list("pk", flat=True))
    elif action not in ("post_add", "post_remove"):
        return
    kind = AuditEntry.ROLE_ADDED if action == "post_add" else AuditEntry.ROLE_REMOVED
    for other in model._default_manager.filter(pk__in=pk_set):
        user, group = (other, instance) if reverse else (instance, other)
        old, new = ("", group.name) if kind == AuditEntry.ROLE_ADDED else (group.name, "")
        write_entry(kind, user, field="rolle", old=old, new=new)


def log_login(sender, request, user, **kwargs):
    """Log a successful login by the user who logged in."""
    write_entry(AuditEntry.LOGIN, user, actor=user)


def log_login_failed(sender, credentials, request=None, **kwargs):
    """Log a failed login with the username tried when that user exists, else as an unknown username, so a password typed into the username field is never stored."""
    User = get_user_model()
    username = credentials.get(User.USERNAME_FIELD, "")
    known = User.objects.filter(**{User.USERNAME_FIELD: username}).exists()
    write_entry(
        AuditEntry.LOGIN_FAILED,
        object_type="bruker",
        object_repr=username if known else "(ukjent brukernavn)",
    )
