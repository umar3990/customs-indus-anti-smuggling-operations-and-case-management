import pytest
from django.urls import reverse

from accounts.models import Role
from organization.models import Lookup, Officer, Unit


@pytest.mark.django_db
def test_guidance_for_all_portal_screens(client, django_user_model):
    manager = django_user_model.objects.create_superuser("manager")
    user = django_user_model.objects.create_user("officer")
    unit = Unit.objects.create(code="SIM-HQ", name="Example", kind="HQ")
    person = Officer.objects.create(code="TEST", name="Sample", designation="Inspector")
    role = Role.objects.create(name="Reader", directory_read=True, network_read=True)
    lookup = Lookup.objects.create(kind="measure", code="KG", label="Kilogram")
    assert b"Help for this page" in client.get("/login/").content
    client.force_login(manager)
    routes = "home profile password admin-password directory create roles activity network roster unit-create person-create roster-import references revisions lookups tariff custody".split()
    pages = [reverse(route) for route in routes]
    for name, obj in (
        ("detail", user),
        ("assignment", user),
        ("reset", user),
        ("role", role),
        ("unit", unit),
        ("unit-edit", unit),
        ("person", person),
        ("person-edit", person),
        ("lookup", lookup),
    ):
        pages.append(reverse(name, args=[obj.pk]))
    for url in pages:
        page = client.get(url)
        assert page.status_code == 200 and page.content.count(b"Help for this page") == 1, url
        assert all(page.context["page_guide"]), url
    client.force_login(user)
    user.accessstate.roles.add(role)
    for name, forbidden in [
        ("directory", "Create account"),
        ("network", "Add unit"),
        ("roster", "Import CSV"),
    ]:
        page = client.get(reverse(name))
        assert page.status_code == 200
        assert forbidden not in page.content.decode()
        assert b"Help for this page" in page.content
