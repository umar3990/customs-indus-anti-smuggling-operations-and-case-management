# Web application starter

A generic Django 5.2 and PostgreSQL 16 project. The starter includes a status page, database health check and Django administration. There are no business modules or default accounts.

## Live demo

Follow the [Render setup guide](docs/render-setup.md) to deploy from GitHub.

## Local start

Install Docker with Compose. On a fresh checkout, generate local credentials once in the repository root with OpenSSL.

```sh
(umask 077; set -C; printf 'SECRET_KEY=%s\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 40)" "$(openssl rand -hex 24)" > .env)
```

If you already have a configured `.env`, keep it. Run the following commands with the Docker daemon available.

```sh
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
```

Open [localhost](http://127.0.0.1:8000/) and sign in with the account you created. Verify your username, then sign out. Check [readiness](http://127.0.0.1:8000/health/) separately. Use [administration](http://127.0.0.1:8000/admin/) with the account you created. Stop services with `docker compose down`. Named volumes retain database and media files.

With the legacy Compose executable, replace `docker compose` with `docker-compose`.

## Working in the repository

- [Development and verification](docs/development.md)
- [Agent instructions](AGENTS.md)
- [Project status](docs/status.md) and [tasks](docs/tasks.md)
- [Decision log](docs/decisions/README.md)
- [Asset handling](Assets/README.md)

- [Design system v1](docs/design-system.md) and [interactive preview](docs/design-preview.html)

## Engineering standards

Read the [contribution guide](CONTRIBUTING.md) and [environment reference](docs/configuration.md). Run `make check` from an activated development environment.

## Progress and review

[Increment tracker](docs/increments.md) · [Scope index](docs/traceability.md) · [Review log](docs/increment-reviews.md) · [Current status](docs/status.md)

## Implementation planning

Start with the [master development plan v2](docs/master-development-plan.md). Business development awaits explicit approval. See the [development plan and public data inventory](docs/development-plan.md) for supporting research.
