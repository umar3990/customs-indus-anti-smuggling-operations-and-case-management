import hashlib
import logging
from datetime import datetime
from tempfile import TemporaryFile

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection
from django.http import FileResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from config import snapshots

from .views import administrator

logger = logging.getLogger(__name__)
REVIEW_SALT = "presentation-snapshot-review"


class UploadForm(forms.Form):
    snapshot = forms.FileField(label="Presentation snapshot")


@administrator
@never_cache
@require_http_methods(["GET", "POST"])
def presentation_snapshot(request):
    if not snapshots.enabled():
        raise PermissionDenied
    context = {"form": UploadForm(), "environment": settings.APP_ENV}
    wants_json = request.headers.get("Accept") == "application/json"
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "download":
            output = TemporaryFile()
            try:
                snapshots.export_snapshot(output)
                stamp = timezone.localtime().strftime("%Y-%m-%d_%H%M%S")
                return FileResponse(output, as_attachment=True, filename=f"indus-{stamp}.snapshot")
            except DatabaseError:
                output.close()
                messages.error(request, "The database was unavailable for a snapshot. Try again.")
                return redirect("presentation-snapshot")
            except Exception:
                output.close()
                raise
        form = context["form"] = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            upload = form.cleaned_data["snapshot"]
            try:
                with snapshots.open_snapshot(upload) as (archive, manifest):
                    with connection.cursor() as cursor:
                        snapshots.compatible(manifest, cursor)
                    upload.seek(0)
                    digest = hashlib.sha256()
                    for chunk in upload.chunks():
                        digest.update(chunk)
                    identity = [request.session.session_key, digest.hexdigest()]
                    if action == "review":
                        saved = timezone.localtime(datetime.fromisoformat(manifest["saved"]))
                        review = {
                            "saved": saved.strftime("%d %b %Y, %H:%M:%S %Z"),
                            "cases": manifest["cases"],
                            "token": signing.dumps(identity, salt=REVIEW_SALT),
                        }
                        if wants_json:
                            return JsonResponse(review)
                        context["review"] = review
                    elif action == "restore":
                        token = request.POST.get("token", "")
                        if signing.loads(token, salt=REVIEW_SALT, max_age=900) != identity:
                            raise snapshots.SnapshotError(
                                "Review this file again before restoring it."
                            )
                        snapshots.restore(
                            archive, manifest, request.user, request.session.session_key
                        )
                        request.session.flush()
                        messages.success(
                            request,
                            "Presentation snapshot restored. Sign in with an account from the snapshot.",
                        )
                        return redirect("login")
                    else:
                        raise snapshots.SnapshotError("Select Review snapshot before restoring.")
            except signing.BadSignature:
                form.add_error(
                    "snapshot", "The review has expired or changed. Review the file again."
                )
            except snapshots.SnapshotError as exc:
                form.add_error("snapshot", str(exc))
            except DatabaseError:
                logger.exception("Presentation snapshot restore or review failed")
                form.add_error(
                    "snapshot",
                    "The database could not complete the operation. Your data has been preserved. Try again.",
                )
        if wants_json:
            return JsonResponse({"error": form.errors.as_text()}, status=400)
    return render(request, "presentation_snapshot.html", context)
