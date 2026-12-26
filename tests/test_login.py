import pytest
from django.conf import settings
from django.contrib.auth import SESSION_KEY
from django.test import Client

pytestmark = pytest.mark.django_db


@pytest.fixture
def account(django_user_model):
    return django_user_model.objects.create_user("demo-reviewer", password="test-only-pass")


def test_protected_workspace(client, account):
    response = client.get("/?tab=review")
    assert response.url == "/login/?next=/%3Ftab%3Dreview"
    login = client.post(
        "/login/",
        {"username": account.username, "password": "test-only-pass", "next": "/?tab=review"},
    )
    assert login.url == "/?tab=review"
    page = client.get("/")
    assert account.username.encode() in page.content
    assert b"Open administration" not in page.content
    assert client.get("/admin/").status_code == 302
    assert "no-store" in page["Cache-Control"]


def test_generic_error(client, account):
    def attempt(username, password):
        page = client.post("/login/", {"username": username, "password": password})
        assert page.status_code == 200
        assert SESSION_KEY not in client.session
        return page.context["form"].non_field_errors().as_text()

    error = attempt(account.username, "incorrect")
    assert error and attempt("unknown", "test-only-pass") == error
    account.is_active = False
    account.save()
    assert attempt(account.username, "test-only-pass") == error


def test_post_only_logout_and_session_invalidation(account):
    client = Client(enforce_csrf_checks=True)
    data = {
        "username": account.username,
        "password": "test-only-pass",
        "next": "https://example.org/",
    }
    assert client.post("/login/", data).status_code == 403
    client.get("/login/")
    data["csrfmiddlewaretoken"] = client.cookies[settings.CSRF_COOKIE_NAME].value
    assert client.post("/login/", data).url == "/"
    old = client.cookies[settings.SESSION_COOKIE_NAME].value
    assert client.get("/logout/").status_code == 405
    assert client.post("/logout/").status_code == 403
    assert client.get("/").status_code == 200
    token = client.cookies[settings.CSRF_COOKIE_NAME].value
    assert client.post("/logout/", {"csrfmiddlewaretoken": token}).url == "/login/"
    assert client.get("/").url == "/login/?next=/"
    client.cookies[settings.SESSION_COOKIE_NAME] = old
    assert client.get("/").url == "/login/?next=/"
