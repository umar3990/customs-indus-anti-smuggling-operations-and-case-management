from django.conf import settings
from django.contrib.auth import SESSION_KEY, logout
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.cache import add_never_cache_headers

from .models import AccessState


def session_policy(get_response):
    def middleware(request):
        if request.path_info == "/health/" or SESSION_KEY not in request.session:
            return get_response(request)
        now = timezone.now().timestamp()
        state = AccessState.objects.filter(user=request.user.pk).first()
        if (
            not state
            or request.session.get("generation") != state.generation
            or now - request.session.get("last_activity", 0) >= settings.IDLE_SECONDS
        ):
            logout(request)
            response = redirect(reverse("login") + "?expired=1")
        elif state.temporary and request.path_info not in (reverse("password"), reverse("logout")):
            response = redirect("password")
        else:
            request.session["last_activity"] = now
            request.temporary_password = state.temporary
            response = get_response(request)
        add_never_cache_headers(response)
        return response

    return middleware
