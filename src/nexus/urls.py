"""Root URL routes: the overview page, login and logout, and the Django admin."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from nexus.views import overview

urlpatterns = [
    path("", overview, name="overview"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("admin/", admin.site.urls),
]
