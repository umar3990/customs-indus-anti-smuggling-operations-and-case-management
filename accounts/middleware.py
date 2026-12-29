from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import SESSION_KEY, logout
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.cache import add_never_cache_headers

from organization.models import Officer, Posting

from .access import Access
from .models import AccessState, record


def _next_params(request, base=None):
    params = dict(base) if base else {}
    full_path = request.get_full_path()
    if (
        request.method in ("GET", "HEAD")
        and full_path != "/"
        and request.path_info not in (reverse("login"), reverse("logout"), reverse("password"))
    ):
        params["next"] = full_path
    return f"?{urlencode(params)}" if params else ""


def session_policy(get_response):
    def middleware(request):
        if request.path_info == "/health/" or SESSION_KEY not in request.session:
            return get_response(request)
        now = timezone.now().timestamp()
        state = AccessState.objects.filter(user=request.user.pk).first()
        # Bound sessions issued before fixed sign-in expiry was introduced.
        if "_session_expiry" not in request.session:
            remaining = settings.SESSION_COOKIE_AGE - (
                now - request.session.get("last_activity", 0)
            )
            request.session.set_expiry(timezone.now() + timezone.timedelta(seconds=remaining))
        if (
            not state
            or request.session.get("generation") != state.generation
            or now - request.session.get("last_activity", 0) >= settings.IDLE_SECONDS
        ):
            logout(request)
            response = redirect(reverse("login") + _next_params(request, {"expired": "1"}))
        elif state.temporary and request.path_info not in (reverse("password"), reverse("logout")):
            response = redirect(reverse("password") + _next_params(request))
        else:
            request.session["last_activity"] = now
            request.temporary_password = state.temporary
            officer = Officer.objects.filter(account_id=request.user.pk).first()
            posting = None
            office = state.office
            if officer:
                office = ""
                if officer.active:
                    posting = (
                        Posting.objects.select_related("unit")
                        .filter(officer=officer, ended=None, unit__active=True)
                        .first()
                    )
                    if posting:
                        office = posting.unit.name
            request.access = Access(
                request.user.is_superuser, office, tuple(state.roles.order_by("name")), posting
            )
            actor = request.user
            response = get_response(request)
            if response.status_code == 403 and request.resolver_match:
                match = request.resolver_match
                target = str(match.kwargs.get("pk", ""))[:40]
                record(actor, f"{request.method} {match.url_name}"[:80], target, denied=True)
        add_never_cache_headers(response)
        return response

    return middleware
