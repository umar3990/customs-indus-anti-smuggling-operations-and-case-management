"""Decrypt the optional shared dev/demo password hash using APP_MASTER_KEY."""

import os
from pathlib import Path

from django.conf import settings
from nacl.encoding import Base64Encoder
from nacl.exceptions import CryptoError
from nacl.public import PrivateKey, SealedBox


def _master_key():
    secret = os.getenv("APP_MASTER_KEY", "").strip()
    if not secret and settings.APP_ENV == "local":
        local_key = Path(settings.BASE_DIR) / ".local" / "render-secrets" / "APP_MASTER_KEY.txt"
        if local_key.exists():
            secret = local_key.read_text(encoding="utf-8").strip()
    return secret


def shared_dev_password_hash():
    if settings.APP_ENV not in ("local", "demo"):
        return None
    secret = _master_key()
    sealed_path = Path(__file__).with_name("shared-dev-password.sealed")
    if not secret or not sealed_path.exists():
        return None
    try:
        key = PrivateKey(secret.encode(), encoder=Base64Encoder)
        value = (
            SealedBox(key).decrypt(sealed_path.read_bytes().strip(), encoder=Base64Encoder).decode()
        )
    except (CryptoError, ValueError, TypeError, OSError):
        return None
    if not value.startswith("pbkdf2_sha256$") or len(value) > 128:
        return None
    return value


def apply_shared_dev_password(user):
    hashed = shared_dev_password_hash()
    if hashed:
        user.password = hashed
        user.save(update_fields=["password"])
        return True
    return False
