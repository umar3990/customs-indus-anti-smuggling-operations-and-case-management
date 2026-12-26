from django.urls import path

from . import review, views

urlpatterns = [
    path("references/", review.references, name="references"),
    path("references/<int:pk>/", review.decide, name="decide"),
    path("revisions/", review.revisions, name="revisions"),
    path("revisions/<int:pk>/", review.revise, name="revise"),
    path("lookups/", review.lookups, name="lookups"),
    path("lookups/<int:pk>/", review.lookups, name="lookup"),
    path("tariff/", review.tariff, name="tariff"),
    path("", views.network, name="network"),
    path("units/new/", views.edit, name="unit-create"),
    path("units/<int:pk>/", views.detail, name="unit"),
    path("units/<int:pk>/edit/", views.edit, name="unit-edit"),
    path("units/<int:pk>/<slug:action>/", views.toggle, name="unit-toggle"),
    path("people/", views.network, {"people": True}, name="roster"),
    path("people/import/", views.upload, name="roster-import"),
    path("people/template.csv", views.sample, name="roster-sample"),
    path("people/new/", views.edit, {"people": True}, name="person-create"),
    path("people/<int:pk>/", views.detail, {"people": True}, name="person"),
    path("people/<int:pk>/edit/", views.edit, {"people": True}, name="person-edit"),
    path("people/<int:pk>/end/<int:posting_id>/", views.end_posting, name="end-posting"),
    path("people/<int:pk>/post/", views.posting, name="post"),
    path("people/<int:pk>/<slug:action>/", views.toggle, {"people": True}, name="person-toggle"),
]
