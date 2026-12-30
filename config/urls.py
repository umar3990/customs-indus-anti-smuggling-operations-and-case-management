from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.db import DatabaseError, connection
from django.http import HttpResponse
from django.urls import include, path

from accounts import views
from accounts.forms import PortalLoginForm
from accounts.snapshot_views import presentation_snapshot
from organization.dashboard import home


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return HttpResponse("Unavailable", status=503)
    return HttpResponse("Ready")


admin.site.index_template = "snapshot_admin_index.html"

urlpatterns = [
    path("accounts/presentation/snapshot/", presentation_snapshot, name="presentation-snapshot"),
    path("", home, name="home"),
    path(
        "login/",
        LoginView.as_view(template_name="login.html", authentication_form=PortalLoginForm),
        name="login",
    ),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("health/", health),
    path("organization/", include("organization.urls")),
    path("shifts/", include("shifts.urls")),
    path("cases/", include("cases.urls")),
    path("custody/", include("custody.urls")),
    path("profile/", views.profile, name="profile"),
    path("password/", views.password, name="password"),
    path("admin/password_change/", views.password, name="admin-password"),
    path("roles/", views.roles, name="roles"),
    path("roles/<int:pk>/", views.roles, name="role"),
    path("roles/<int:pk>/delete/", views.delete_role, name="role-delete"),
    path("accounts/<int:pk>/access/", views.assignment, name="assignment"),
    path("activity/", views.activity, name="activity"),
    path("accounts/", views.directory, name="directory"),
    path("accounts/presentation/", views.presentation_setup, name="presentation-setup"),
    path("accounts/new/", views.create, name="create"),
    path("accounts/<int:pk>/", views.profile, name="detail"),
    path("accounts/<int:pk>/reset/", views.reset, name="reset"),
    path("accounts/<int:pk>/activate/", views.status, {"active": True}, name="activate"),
    path("accounts/<int:pk>/deactivate/", views.status, {"active": False}, name="deactivate"),
    path("admin/", admin.site.urls),
]
