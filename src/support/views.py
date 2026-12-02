"""The employee pages: reporting a problem and the page for one ticket."""
from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from inventory.models import Equipment
from support.models import Ticket


class ReportForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["description", "equipment"]
        labels = {"description": "Hva er problemet?", "equipment": "Gjelder det utstyret ditt?"}

    def __init__(self, *args, user, **kwargs):
        """Offer only the reporter's own equipment that is not retired (ADR 0017)."""
        super().__init__(*args, **kwargs)
        self.fields["equipment"].queryset = Equipment.objects.filter(assigned_to=user).exclude(
            status=Equipment.RETIRED
        )


def report(request):
    """Show the one-field form; on a valid post, file the ticket for the logged-in user and open its page."""
    form = ReportForm(request.POST or None, user=request.user)
    if form.is_valid():
        form.instance.reporter = request.user
        ticket = form.save()
        messages.success(request, "Henvendelsen er registrert.")
        return redirect("ticket", pk=ticket.pk)
    return render(request, "support/report.html", {"form": form})


def ticket(request, pk):
    """Show a ticket to its reporter; everyone else gets 404, so its existence is not revealed."""
    return render(request, "support/ticket.html", {
        "ticket": get_object_or_404(Ticket, pk=pk, reporter=request.user),
    })
