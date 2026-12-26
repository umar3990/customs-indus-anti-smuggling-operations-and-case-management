from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from .models import FACILITIES, STATIONS
from .services import visible_people, visible_units


@never_cache
@login_required
def home(request):
    totals = None
    if request.access.organization:
        totals = (
            visible_units(request.access)
            .filter(active=True)
            .aggregate(
                offices=Count("pk", filter=~Q(kind__in=STATIONS + FACILITIES)),
                stations=Count("pk", filter=Q(kind__in=STATIONS)),
                facilities=Count("pk", filter=Q(kind__in=FACILITIES)),
            )
        )
        totals["people"] = visible_people(request.access).filter(active=True).count()
    return render(request, "index.html", {"totals": totals})
