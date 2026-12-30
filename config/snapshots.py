"""Portable rehearsal files for the PostgreSQL database used by this installation."""

import json
from contextlib import contextmanager
from tempfile import TemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from django.apps import apps
from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import connection, transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from nacl.bindings import crypto_secretstream as stream
from nacl.exceptions import CryptoError
from psycopg import sql

from accounts.models import record
from cases.models import Case

BLOCK = 256 * 1024
MAGIC = b"INDUS-SNAPSHOT-1\n"


class SnapshotError(ValueError):
    pass


def enabled():
    return settings.APP_ENV in {"local", "demo", "test"}


def key():
    db = connection.settings_dict
    identity = json.dumps([settings.APP_ENV, db["HOST"], db["PORT"], db["NAME"]])
    return salted_hmac("customs-indus.presentation.v1", identity, algorithm="sha256").digest()


def encrypt(source, target):
    state = stream.crypto_secretstream_xchacha20poly1305_state()
    target.write(MAGIC + stream.crypto_secretstream_xchacha20poly1305_init_push(state, key()))
    while True:
        chunk = source.read(BLOCK)
        tag = (
            stream.crypto_secretstream_xchacha20poly1305_TAG_MESSAGE
            if chunk
            else stream.crypto_secretstream_xchacha20poly1305_TAG_FINAL
        )
        frame = stream.crypto_secretstream_xchacha20poly1305_push(state, chunk, tag=tag)
        target.write(len(frame).to_bytes(4, "big"))
        target.write(frame)
        if not chunk:
            break


@contextmanager
def open_snapshot(upload):
    with TemporaryFile() as plain:
        try:
            if upload.read(len(MAGIC)) != MAGIC:
                raise SnapshotError(
                    "Choose a presentation snapshot downloaded from this installation."
                )
            state = stream.crypto_secretstream_xchacha20poly1305_state()
            header = upload.read(stream.crypto_secretstream_xchacha20poly1305_HEADERBYTES)
            stream.crypto_secretstream_xchacha20poly1305_init_pull(state, header, key())
            # A partial data block can be followed by the final frame. Frame lengths
            # are explicit so truncation, reordering and trailing bytes fail closed.
            while True:
                size = int.from_bytes(upload.read(4), "big")
                if not 0 < size <= BLOCK + stream.crypto_secretstream_xchacha20poly1305_ABYTES:
                    raise ValueError
                data, tag = stream.crypto_secretstream_xchacha20poly1305_pull(
                    state, upload.read(size)
                )
                if tag == stream.crypto_secretstream_xchacha20poly1305_TAG_FINAL:
                    if data or upload.read(1):
                        raise ValueError
                    break
                plain.write(data)
        except (CryptoError, ValueError) as exc:
            raise SnapshotError(
                "This file is incomplete, altered or from another installation."
            ) from exc
        with ZipFile(plain) as archive:
            yield archive, json.loads(archive.read("snapshot.json"))


def tables():
    return sorted(
        {
            m._meta.db_table
            for m in apps.get_models(include_auto_created=True)
            if m._meta.managed and not m._meta.proxy
        }
    )


def lock(cursor, names, exclusive):
    cursor.execute("SET LOCAL lock_timeout = '5s'")
    mode = sql.SQL("ACCESS EXCLUSIVE" if exclusive else "SHARE")
    cursor.execute(
        sql.SQL("LOCK TABLE {} IN {} MODE").format(
            sql.SQL(", ").join(map(sql.Identifier, names)), mode
        )
    )


def schema(cursor):
    cursor.execute("SELECT app, name FROM django_migrations ORDER BY app, name")
    return [list(row) for row in cursor.fetchall()]


def sequences(cursor, names):
    cursor.execute(
        """
        SELECT s.relname, p.seqincrement FROM pg_class s
        JOIN pg_sequence p ON p.seqrelid=s.oid
        JOIN pg_depend d ON d.objid=s.oid AND d.classid='pg_class'::regclass
            AND d.refclassid='pg_class'::regclass AND d.deptype IN ('a','i')
        JOIN pg_class t ON t.oid=d.refobjid
        WHERE t.relnamespace=current_schema()::regnamespace AND t.relname=ANY(%s)
    """,
        [names],
    )
    return dict(cursor.fetchall())


def export_snapshot(output):
    names = tables()
    with TemporaryFile() as plain:
        with (
            transaction.atomic(),
            connection.cursor() as cursor,
            ZipFile(plain, "w", ZIP_DEFLATED) as archive,
        ):
            lock(cursor, names + ["django_migrations"], False)
            next_values = {}
            for name, increment in sequences(cursor, names).items():
                cursor.execute(
                    sql.SQL("SELECT last_value, is_called FROM {}").format(sql.Identifier(name))
                )
                value, called = cursor.fetchone()
                next_values[name] = value + increment if called else value
            manifest = {
                "saved": timezone.now().isoformat(),
                "cases": Case.objects.count(),
                "tables": names,
                "migrations": schema(cursor),
                "sequences": next_values,
            }
            archive.writestr("snapshot.json", json.dumps(manifest))
            for name in names:
                if name == "django_session":
                    continue
                statement = sql.SQL("COPY {} TO STDOUT").format(sql.Identifier(name))
                with (
                    archive.open(name, "w", force_zip64=True) as file,
                    cursor.copy(statement) as rows,
                ):
                    for row in rows:
                        file.write(row)
        plain.seek(0)
        encrypt(plain, output)
    output.seek(0)


def compatible(manifest, cursor):
    if manifest["tables"] != tables() or manifest["migrations"] != schema(cursor):
        raise SnapshotError("This snapshot requires the database schema used when it was saved.")


@transaction.atomic
def restore(archive, manifest, actor, session_key):
    names = tables()
    with connection.cursor() as cursor:
        lock(cursor, names + ["django_migrations"], True)
        if not Session.objects.filter(
            session_key=session_key, expire_date__gt=timezone.now()
        ).exists():
            raise SnapshotError("Your session has ended. Sign in and review the snapshot again.")
        compatible(manifest, cursor)
        if set(sequences(cursor, names)) != set(manifest["sequences"]):
            raise SnapshotError("The database sequences differ from the saved schema.")
        cursor.execute(
            sql.SQL("TRUNCATE {}").format(sql.SQL(", ").join(map(sql.Identifier, names)))
        )
        for name in names:
            if name == "django_session":
                continue
            statement = sql.SQL("COPY {} FROM STDIN").format(sql.Identifier(name))
            with archive.open(name) as file, cursor.copy(statement) as rows:
                while chunk := file.read(BLOCK):
                    rows.write(chunk)
        for name, value in manifest["sequences"].items():
            cursor.execute(
                sql.SQL("ALTER SEQUENCE {} RESTART WITH {}").format(
                    sql.Identifier(name), sql.Literal(value)
                )
            )
        record(actor, "Restored presentation snapshot", manifest["saved"])
