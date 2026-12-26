"""Apply only reviewed demo identities. Never import database dumps or real credentials."""

import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from nacl.encoding import Base64Encoder
from nacl.exceptions import CryptoError
from nacl.public import PrivateKey, SealedBox

from accounts.models import AccessState, Event, Role, SeedReceipt

from .seed_plan import BATCH, ROLES, USERNAMES


def provision(secret, sealed=None):
    if settings.APP_ENV != "demo" or not secret:
        return
    if SeedReceipt.objects.filter(batch=BATCH).exists():
        return
    try:
        if sealed is None:
            sealed = Path(__file__).with_name(f"{BATCH}.sealed").read_bytes().strip()
        key = PrivateKey(secret.strip().encode(), encoder=Base64Encoder)
        data = json.loads(SealedBox(key).decrypt(sealed, encoder=Base64Encoder))
        hashes = data["hashes"]
        if (
            data["batch"] != BATCH
            or set(hashes) != set(USERNAMES)
            or not all(
                isinstance(v, str) and v.startswith("pbkdf2_sha256$") and len(v) <= 128
                for v in hashes.values()
            )
        ):
            raise ValueError
    except (CryptoError, ValueError, TypeError, KeyError, OSError):
        print("Demo provisioning skipped. Check APP_MASTER_KEY and sealed batch.")
        return

    users = get_user_model().objects
    with transaction.atomic():
        _, new = SeedReceipt.objects.get_or_create(batch=BATCH)
        if not new:
            return
        created = []
        for username in USERNAMES:
            if users.filter(username__iexact=username).exists():
                continue
            manager = username == "admin"
            if manager and users.filter(is_superuser=True).exists():
                continue
            if not manager:
                name, directory, audit = ROLES[username]
                if Role.objects.filter(name__iexact=name).exists():
                    continue
                role = Role.objects.create(name=name, directory_read=directory, audit_read=audit)
            user = users.create(
                username=username, password=hashes[username], is_staff=manager, is_superuser=manager
            )
            state = AccessState.objects.create(user=user, temporary=True)
            if not manager:
                state.roles.add(role)
            created.append(user.pk)
        Event.objects.create(
            actor="Demo provisioning",
            action="Demo setup applied",
            target=BATCH,
            changes={"accounts": created},
        )
    print(
        f"Demo setup applied. Created {len(created)} accounts, skipped {len(USERNAMES) - len(created)}."
    )
