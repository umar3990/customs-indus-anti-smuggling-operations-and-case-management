import pytest
from django.core.exceptions import ImproperlyConfigured

from config.environment import LOCAL_HOSTS, load_runtime

BASE = {"SECRET_KEY": "test-only", "DATABASE_URL": "postgresql://user:hidden@localhost/db"}


def test_local_defaults():
    runtime = load_runtime(BASE)
    assert runtime.hosts == LOCAL_HOSTS
    assert runtime.time_zone == "UTC"
    assert not runtime.debug and not runtime.hosted
    assert "hidden" not in repr(runtime)
    assert "test-only" not in repr(runtime)


def test_render_and_explicit_hosts():
    runtime = load_runtime(
        {
            **BASE,
            "RENDER_EXTERNAL_HOSTNAME": "app.example.org",
            "ALLOWED_HOSTS": "demo.example.org, app.example.org, ",
            "TRUST_HTTPS_PROXY": "true",
            "APP_TIME_ZONE": "Asia/Karachi",
        }
    )
    assert runtime.hosted and runtime.trust_proxy
    assert runtime.hosts == ("demo.example.org", "app.example.org")
    assert runtime.time_zone == "Asia/Karachi"


@pytest.mark.parametrize(
    "overrides,field",
    [
        ({"SECRET_KEY": " "}, "SECRET_KEY"),
        ({"DATABASE_URL": ""}, "DATABASE_URL"),
        ({"DATABASE_URL": "bad://user:hidden@host/db"}, "DATABASE_URL"),
        ({"DATABASE_URL": "sqlite:///db"}, "DATABASE_URL"),
        ({"APP_ENV": "prodution"}, "APP_ENV"),
        ({"APP_ENV": "production"}, "ALLOWED_HOSTS"),
        ({"APP_ENV": "demo", "DEBUG": "1"}, "DEBUG"),
        ({"DEBUG": "yes"}, "DEBUG"),
        ({"APP_ENV": "local", "RENDER_EXTERNAL_HOSTNAME": "app.example.org"}, "APP_ENV"),
        ({"TRUST_HTTPS_PROXY": "true", "DEBUG": "true"}, "DEBUG"),
        ({"APP_TIME_ZONE": "Unknown/Invalid"}, "APP_TIME_ZONE"),
        ({"ALLOWED_HOSTS": "*"}, "ALLOWED_HOSTS"),
        ({"ALLOWED_HOSTS": "https://example.org"}, "ALLOWED_HOSTS"),
    ],
)
def test_invalid_settings_fail_without_disclosing_credentials(overrides, field):
    with pytest.raises(ImproperlyConfigured, match=field) as exc:
        load_runtime({**BASE, **overrides})
    assert "hidden" not in str(exc.value)
