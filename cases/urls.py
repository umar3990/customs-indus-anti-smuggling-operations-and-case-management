from django.urls import path

from . import command, views

urlpatterns = [
    path("command/", command.dashboard, name="command"),
    path("", views.register, name="cases"),
    path("new/", views.create, name="case-new"),
    path("reconcile/", views.reconcile, name="case-reconcile"),
    path("<uuid:ref>/", views.detail, name="case-detail"),
    path("<uuid:ref>/papers/prepare/", views.prepare, name="case-print"),
    path("<uuid:ref>/files/<int:pk>/", views.download, name="case-download"),
    path("<uuid:ref>/decisions/", views.outcomes, name="case-outcomes"),
    path("<uuid:ref>/<slug:tab>/", views.detail, name="case-tab"),
]
