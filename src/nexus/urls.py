"""Root URL routes: the overview page and the Django admin."""
from django.contrib import admin
from django.urls import path

from nexus.views import overview

urlpatterns = [
    path("", overview, name="overview"),
    path("admin/", admin.site.urls),
]
