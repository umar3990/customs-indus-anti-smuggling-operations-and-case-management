from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="custody"),
    path("case/<uuid:ref>/", views.dashboard, name="case-packaging"),
    path("lookup/", views.lookup, name="custody-lookup"),
    path("packages/<str:code>/", views.package_detail, name="custody-package"),
    path("packages/<str:code>/label/", views.package_label, name="custody-label"),
    path("packages/<str:code>/seals/", views.seal_issue, name="custody-seal-issue"),
    path("seals/<int:pk>/action/", views.seal_action, name="custody-seal-action"),
    path("packages/<str:code>/dispatch/", views.dispatch_create, name="custody-dispatch"),
    path("dispatches/<int:pk>/receive/", views.dispatch_receive, name="custody-receive"),
    path("discrepancies/<int:pk>/", views.discrepancy_detail, name="custody-discrepancy"),
    path("packages/<str:code>/storage/", views.storage_record, name="custody-storage"),
    path("packages/<str:code>/expiry/", views.expiry_assign, name="custody-expiry"),
    path("expiry/<int:pk>/complete/", views.expiry_complete, name="custody-expiry-complete"),
]
