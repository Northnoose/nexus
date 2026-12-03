"""Root URL routes: the overview page, reporting and following tickets, login, logout and changing one's own password, and the Django admin."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from nexus.views import overview
from support.views import report, ticket

urlpatterns = [
    path("", overview, name="overview"),
    path("tickets/new/", report, name="report"),
    path("tickets/<int:pk>/", ticket, name="ticket"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("password/", auth_views.PasswordChangeView.as_view(template_name="password-change.html"), name="password_change"),
    path("password/done/", auth_views.PasswordChangeDoneView.as_view(template_name="password-change-done.html"), name="password_change_done"),
    path("admin/", admin.site.urls),
]
