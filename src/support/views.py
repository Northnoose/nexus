"""The employee pages: reporting a problem and the page for one ticket."""
from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from inventory.models import Equipment
from support.models import Comment, Ticket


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


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        labels = {"text": "Ny kommentar"}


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
    """Show a ticket and its comments to its reporter, who may comment on an open ticket or reopen a resolved one; everyone else gets 404, so its existence is not revealed."""
    ticket = get_object_or_404(Ticket, pk=pk, reporter=request.user)
    if "reopen" in request.POST:
        ticket.reopen()
        return redirect("ticket", pk=pk)
    form = None if ticket.status == Ticket.RESOLVED else CommentForm(request.POST or None)
    if form is not None and form.is_valid():
        form.instance.ticket, form.instance.author = ticket, request.user
        form.save()
        ticket.commented_by(request.user)
        return redirect("ticket", pk=pk)
    return render(request, "support/ticket.html", {"ticket": ticket, "form": form})
