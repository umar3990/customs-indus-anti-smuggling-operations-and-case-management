"""Run locally with python -m config.prepare_demo. Never print private material."""

import json
import os
import secrets
from pathlib import Path

from django.contrib.auth.hashers import PBKDF2PasswordHasher
from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey, PublicKey, SealedBox

from .seed_plan import BATCH, USERNAMES


def write_once(path, content):
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content + "\n")


def prepare():
    root = Path(__file__).resolve().parent.parent
    private = root / ".local" / "render-secrets"
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    public_file = root / "config" / "demo-public.key"
    output = root / "config" / f"{BATCH}.sealed"
    if output.exists():
        raise SystemExit("Batch already prepared. Use a new reviewed batch ID.")
    if not public_file.exists():
        key = PrivateKey.generate()
        write_once(private / "APP_MASTER_KEY.txt", key.encode(Base64Encoder).decode())
        write_once(public_file, key.public_key.encode(Base64Encoder).decode())
    public = PublicKey(public_file.read_text().strip(), encoder=Base64Encoder)
    passwords = {name: secrets.token_urlsafe(24) for name in USERNAMES}
    hasher = PBKDF2PasswordHasher()
    hashes = {name: hasher.encode(value, hasher.salt()) for name, value in passwords.items()}
    payload = json.dumps({"batch": BATCH, "hashes": hashes}).encode()
    write_once(private / f"{BATCH}-logins.txt", "\n".join(f"{k} {v}" for k, v in passwords.items()))
    write_once(output, SealedBox(public).encrypt(payload, encoder=Base64Encoder).decode())
    output.chmod(0o644)
    print("Encrypted batch prepared. Private material is under .local/render-secrets/.")


if __name__ == "__main__":
    os.umask(0o077)
    prepare()
