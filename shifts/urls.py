from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="shifts"),
    path("calendar/", views.calendar, name="shift-calendar"),
    path("rules/", views.rules, name="shift-rules"),
    path("alerts/", views.dashboard, {"alerts": True}, name="shift-alerts"),
    path("<int:pk>/", views.detail, name="shift-detail"),
]
