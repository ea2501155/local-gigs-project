from datetime import date

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from .forms import BookingRequestForm, GigForm, LineupFormSet
from .models import Genre, Gig, Playing, Venue


def gigs_with_lineups():
    performances = (
        Playing.objects.exclude(status__iexact="Cancelled")
        .select_related("band__genre")
        .order_by("slot_order", "band__name")
    )
    return (
        Gig.objects.select_related("venue", "genre")
        .prefetch_related(Prefetch("playings", queryset=performances, to_attr="lineup"))
        .order_by("date", "name", "pk")
    )


def upcoming_gigs():
    return gigs_with_lineups().filter(date__gte=timezone.localdate(), status__in=["Scheduled", "Sold Out"])


@require_GET
def index(request):
    headliners = Playing.objects.filter(role__iexact="Headliner").exclude(status__iexact="Cancelled")
    gigs = upcoming_gigs().filter(pk__in=headliners.values("gig_id"))[:3]
    return render(request, "index.html", {"gigs": gigs})


@require_GET
def gig_list(request):
    query = request.GET.get("q", "").strip()
    genre = request.GET.get("genre", "").strip()
    venue = request.GET.get("venue", "").strip()
    from_date = request.GET.get("date", "").strip()
    if request.user.is_active and request.user.is_staff:
        gigs = gigs_with_lineups()
    else:
        gigs = upcoming_gigs()
    if query:
        matching_bands = Playing.objects.filter(
            Q(band__name__icontains=query) | Q(band__genre__genre_name__icontains=query)
        ).exclude(status__iexact="Cancelled")
        gigs = gigs.filter(
            Q(name__icontains=query) | Q(venue__name__icontains=query)
            | Q(genre__genre_name__icontains=query) | Q(pk__in=matching_bands.values("gig_id"))
        )
    if genre:
        gigs = gigs.filter(genre__genre_name=genre)
    if venue:
        gigs = gigs.filter(venue__name=venue)

    filter_error = ""
    if from_date:
        try:
            gigs = gigs.filter(date__gte=date.fromisoformat(from_date))
        except ValueError:
            gigs = gigs.none()
            filter_error = "Enter a valid starting date."

    return render(request, "gigs.html", {
        "gigs": gigs,
        "genres": Genre.objects.order_by("genre_name"),
        "venues": Venue.objects.order_by("name"),
        "query": query, "selected_genre": genre, "selected_venue": venue,
        "from_date": from_date, "filter_error": filter_error,
    })


@require_GET
def venue_list(request):
    venues = (
        Venue.objects.select_related("promoter")
        .prefetch_related(Prefetch("gigs", queryset=upcoming_gigs()))
        .order_by("name")
    )
    return render(request, "venue.html", {"venues": venues})


@require_http_methods(["GET", "POST"])
def booking_request(request):
    if request.method == "POST":
        form = BookingRequestForm(request.POST)
        if form.is_valid():
            booking = form.save()
            messages.success(request, f"Your request to play at {booking.venue.name} has been received.")
            return redirect("booking_request")
    else:
        form = BookingRequestForm(initial={"venue": request.GET.get("venue", "")})
    return render(request, "booking.html", {"form": form})


@staff_member_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def gig_form(request, pk=None):
    gig = None
    if pk is not None:
        queryset = Gig.objects.select_for_update() if request.method == "POST" else Gig.objects.all()
        gig = get_object_or_404(queryset, pk=pk)
    playings = gig.playings.order_by("slot_order", "band_id") if gig else []
    has_lineup = any(key.startswith("lineup-") for key in request.POST)
    lineup = LineupFormSet(request.POST if has_lineup else None, playings=playings)
    if request.method == "POST":
        form = GigForm(request.POST, instance=gig)
        lineup_valid = not lineup.is_bound or lineup.is_valid()
        if form.is_valid() and lineup_valid:
            saved_gig = form.save()
            if lineup.is_bound:
                lineup.save(saved_gig)
            return redirect("gig_list")
    else:
        form = GigForm(instance=gig)
    return render(request, "gig_form.html", {"form": form, "gig": gig, "lineup_formset": lineup})


@staff_member_required
@require_http_methods(["GET", "POST"])
def gig_delete(request, pk):
    gig = get_object_or_404(Gig, pk=pk)
    if request.method == "POST":
        gig.delete()
        return redirect("gig_list")
    return render(request, "gig_confirm_delete.html", {"gig": gig})
