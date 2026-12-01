"""App config for accounts: syncs the roles after migrate and puts every new user in Ansatt."""
from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate, post_save


class AccountsConfig(AppConfig):
    name = "accounts"
    verbose_name = "Brukere og organisasjon"

    def ready(self):
        """Connect the role sync and the Ansatt membership signal."""
        from accounts.roles import add_new_user_to_employees, sync_roles

        post_migrate.connect(sync_roles, dispatch_uid="accounts.sync_roles")
        post_save.connect(add_new_user_to_employees, sender=settings.AUTH_USER_MODEL)
