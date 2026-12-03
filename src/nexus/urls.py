"""Root URL routes: the overview page, reporting and following tickets, login, logout and changing one's own password, and the Django admin."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from accounts.forms import LoginForm
from accounts.views import PasswordChange
from nexus.views import overview
from support.views import report, ticket

urlpatterns = [
    path("", overview, name="overview"),
    path("tickets/new/", report, name="report"),
    path("tickets/<int:pk>/", ticket, name="ticket"),
    path("login/", auth_views.LoginView.as_view(authentication_form=LoginForm), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("password/", PasswordChange.as_view(), name="password_change"),
    path("admin/", admin.site.urls),
]
