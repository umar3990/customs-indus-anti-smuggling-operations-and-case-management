# Development and verification

## Development environment

The [container instructions](../README.md) build the runtime without installing development tools in the image. Run `./start` from the repository root to rebuild and restart after editing sources. For interactive development, use Python 3.12, Node 22, PostgreSQL 16, Pango and a system font. Create a dedicated local database and login. Allow that login to create test databases only in a development environment.

Export a random SECRET_KEY and DATABASE_URL in the shell. The native application reads environment variables directly. Compose reads .env automatically. Use a PostgreSQL URL of the form `postgresql://user:password@127.0.0.1:5432/database` with URL-encoded credentials.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm ci
npm run build
python manage.py check
python manage.py migrate
python manage.py collectstatic --noinput
python -m pytest
npx playwright install chromium
python manage.py runserver 127.0.0.1:8000 --noreload
```

For browser tests use a disposable non-staff account on that local database. Set I01_USER to its username and I01_PASSWORD to its temporary password in the test environment. Never use real credentials. From another activated terminal run `npx playwright test tests/browser.spec.js`. The smoke test checks public readiness, branding, theme persistence, keyboard password reveal, accessibility, Chart.js and sign-in, session and sign-out behavior. Rebuild and collect static files after changing frontend sources. The document test exercises PDF, QR and barcode rendering.

Dependency inputs live in the .in files. Refresh pins using uv with Python 3.12.

```sh
uv pip compile --python-version 3.12 requirements.in -o requirements.txt
uv pip compile --python-version 3.12 requirements-dev.in -c requirements.txt -o requirements-dev.txt
uv pip compile --python-version 3.12 requirements-s3.in -c requirements.txt -o requirements-s3.txt
```

## Optional hosted environment

For a Docker web service use the Dockerfile and supply SECRET_KEY, DATABASE_URL and ALLOWED_HOSTS (comma-separated hostnames). Render's external hostname is also recognized. Use TRUST_HTTPS_PROXY=1 only behind a trusted HTTPS proxy that sets the forwarded protocol. The default single-instance command runs `python manage.py migrate --noinput` before serving traffic. See [Render setup](render-setup.md) for existing services. The default command reads PORT. Use /health/ for readiness.

Media defaults to local storage without a public media route. For persistent remote storage install `requirements-s3.txt` (Docker build argument `WITH_S3=1`) and set AWS_STORAGE_BUCKET_NAME, AWS_S3_REGION_NAME and credentials through the environment, plus AWS_S3_ENDPOINT_URL if needed. Keep the bucket private. Never upload source documents to a test environment.

## Review changes

Run these commands from the repository root.

```sh
git status --short --untracked-files=all
git diff
git diff --cached
git diff --check
git diff --cached --check
```

Review untracked files separately. For documentation, follow changed links and confirm paths and examples match the repository.

## Verify behavior

For implementation changes, run relevant tests and broader checks where available. Cover the expected behavior and relevant failure cases. For bug fixes, reproduce the issue and verify the fix. If automated coverage is unavailable, record manual steps, expected results and observations.

## Design preview

See the [theme system](design-system.md) for reusable assets, configuration and browser tests.

## Repeatable checks

After installing dependencies and exporting [environment settings](configuration.md), run `make check` for Python lint, formatting, frontend build, Django checks, migration drift and backend tests. Run `make format` to apply Python formatting. For the complete browser suite use the [disposable officer and manager setup](handoff.md#reproduce-the-review). The account suite creates synthetic accounts. Use only an isolated test database.

## I02 migration

Apply the accounts migration before serving traffic. Sessions created before I02 require a fresh login. AccessState rows are initialized at login or account management. Existing password hashes and user IDs remain unchanged. The branded directory manages ordinary accounts. Django user administration is disabled to keep deletion and password reset from bypassing the portal. Existing administrator and demo bootstrap credentials are separate from temporary officer passwords.

Keep the new table on rollback. Earlier code cannot enforce temporary password replacement or session generations. Restrict access before rollback, invalidate sessions and resolve outstanding temporary credentials before reopening.

Run Gunicorn from the repository root so it loads `gunicorn.conf.py`. The four request threads allow account navigation while a browser holds an idle connection. The container includes the same file. The local concurrency regression is in `tests/accounts.spec.js`.

## Public references

Run `python manage.py stage_references` for a read-only comparison, then `python manage.py stage_references --stage` to queue the bundled extract. Demo startup queues it automatically. The local snapshot fingerprint identifies normalized CSV content, not the underlying publication. Pack receipt time is local ingestion time. Verify source dates, legal validity and amendments independently. Preserve organization migration 0002 and its review history during code rollback.
