"""Parse deployment configuration once, without reading files or logging secret values."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]")
ENVIRONMENTS = ("local", "test", "demo", "production")


def required(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Set {name} to a non-empty value.")
    return value


def flag(env: Mapping[str, str], name: str) -> bool:
    match env.get(name, "0").strip().lower():
        case "1" | "true":
            return True
        case "0" | "false":
            return False
        case _:
            raise ImproperlyConfigured(f"{name} must be 1, 0, true or false.")


@dataclass(frozen=True)
class Runtime:
    environment: str
    secret_key: str = field(repr=False)
    database: dict = field(repr=False)
    debug: bool
    hosts: tuple[str, ...]
    trust_proxy: bool
    time_zone: str

    @property
    def hosted(self) -> bool:
        return self.environment in {"demo", "production"}


def load_runtime(env: Mapping[str, str]) -> Runtime:
    render_host = env.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
    name = env.get("APP_ENV", "demo" if render_host else "local").strip().lower()
    if name not in ENVIRONMENTS:
        raise ImproperlyConfigured(f"APP_ENV must be one of {', '.join(ENVIRONMENTS)}.")
    hosted = name in {"demo", "production"}
    debug = flag(env, "DEBUG")
    proxy = flag(env, "TRUST_HTTPS_PROXY")
    if render_host and not hosted:
        raise ImproperlyConfigured("Render requires APP_ENV=demo or production.")
    if debug and (hosted or proxy):
        raise ImproperlyConfigured("DEBUG must be disabled for hosted or proxied environments.")

    hosts = [part.strip() for part in env.get("ALLOWED_HOSTS", "").split(",") if part.strip()]
    if render_host:
        hosts.append(render_host)
    if hosted and not hosts:
        raise ImproperlyConfigured("Set ALLOWED_HOSTS or RENDER_EXTERNAL_HOSTNAME.")
    if any("*" in host or "/" in host or " " in host for host in hosts):
        raise ImproperlyConfigured("ALLOWED_HOSTS requires hostnames without wildcards or URLs.")

    zone = env.get("APP_TIME_ZONE", "UTC").strip()
    try:
        ZoneInfo(zone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ImproperlyConfigured("APP_TIME_ZONE must be a valid IANA time zone.") from None

    secret = required(env, "SECRET_KEY")
    url = required(env, "DATABASE_URL")
    try:
        database = dj_database_url.parse(url)
    except ValueError:
        raise ImproperlyConfigured("Invalid DATABASE_URL. Check URL encoding.") from None
    if database["ENGINE"] != "django.db.backends.postgresql" or not database.get("NAME"):
        raise ImproperlyConfigured("DATABASE_URL must identify a PostgreSQL database.")
    return Runtime(
        name, secret, database, debug, tuple(dict.fromkeys(hosts or LOCAL_HOSTS)), proxy, zone
    )


def policy_number(env: Mapping[str, str], key: str, default: int, minimum: int = 1) -> int:
    try:
        value = int(env.get(key, str(default)))
    except ValueError as exc:
        raise ImproperlyConfigured(f"{key} must be an integer.") from exc
    if value < minimum:
        raise ImproperlyConfigured(f"{key} must be at least {minimum}.")
    return value
