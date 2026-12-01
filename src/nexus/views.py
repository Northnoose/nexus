"""Project-level views."""
from django.shortcuts import render


def overview(request):
    """Render the single overview page the managing director asked for."""
    return render(request, "overview.html")
