# Customs Indus Demo Workbench (Standalone Node.js Edition)

Self-contained Express + EJS + SQLite sandbox designed to sit safely inside `demo-workbench-node/` alongside the original Customs Indus Django/PostgreSQL repository—without modifying, replacing, or requiring any Django or PostgreSQL components.

## Key Properties

- **100% Independent:** Uses only its own `package.json` (`express`, `ejs`, `express-session`, `bcryptjs`) and Node.js 22+ built-in `node:sqlite`. Zero Django, Python, or PostgreSQL dependencies.
- **Isolated SQLite Sandbox:** Automatically creates and seeds `data/demo-workbench.sqlite` on startup with 15 real schema tables (10 populated, 5 empty, 64 synthetic records, 66 columns, 13 FK links). Never connects to PostgreSQL or reads main-app secrets.
- **Direct No-Login Access:** Opens directly to the Dashboard, Database Explorer, Scenario Simulator, and CRUD Testing Interface with full synthetic data visibility.
- **CSRF Protected:** Preserves strict synchronizer-token CSRF verification (`X-CSRF-Token` header and `csrfmiddlewaretoken` form field), `Origin` verification, and `HttpOnly; SameSite=None; Secure; Partitioned` session cookies behind HTTPS reverse proxies (`SameSite=Lax` on plain HTTP localhost).
- **Configurable Mount Path:** Set `BASE_PATH=/demo-workbench` (default), `BASE_PATH=/`, or any subpath such as `BASE_PATH=/sandbox/indus`.

## Requirements

- **Node.js 22.5+** (includes `node:sqlite`)
- **npm**

## Quick Start

```bash
cd demo-workbench-node
npm install
cp .env.example .env   # optional — sensible defaults work out of the box
npm start
```

Open:

- Dashboard: `http://localhost:3001/demo-workbench/`
- Database Explorer: `http://localhost:3001/demo-workbench/database/`
- Scenario Simulator: `http://localhost:3001/demo-workbench/scenarios/`
- CRUD Testing UI: `http://localhost:3001/demo-workbench/testing/`
- Health check: `http://localhost:3001/health/`

## Configuration (`.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `HOST` | `0.0.0.0` | Network interface to bind |
| `PORT` | `3001` | HTTP port |
| `BASE_PATH` | `/demo-workbench` | URL prefix for all routes, API calls, and static assets (use `/` for root) |
| `SESSION_SECRET` | random per process | Session signing key (set explicitly for multi-restart consistency) |
| `DEMO_WORKBENCH_DB_PATH` | `demo-workbench.sqlite` | Filename inside `./data/` (path-confined) |
| `CSRF_TRUSTED_ORIGINS` | empty | Comma-separated extra origins allowed for state-changing requests |
| `FORCE_SECURE_COOKIE` | `0` | Set to `1` if HTTPS proxy omits `X-Forwarded-Proto` |

## Testing & Linting

```bash
npm run lint
npm test
```

## Integration Notes for the Original Django Repository

1. Place this folder at `<repo-root>/demo-workbench-node/`.
2. Do **not** commit `node_modules/`, `.env`, or generated `data/*.sqlite` files (already covered by `demo-workbench-node/.gitignore`).
3. Run it as a separate process or reverse-proxy `/demo-workbench/` from Nginx/Caddy/Render to `http://127.0.0.1:3001/demo-workbench/`.
4. Keep the main Django application and its PostgreSQL database untouched—the workbench never touches them.

## Discovered Schema Inventory (15 Tables)

- **Populated (10):** `auth_user` (6), `accounts_accessstate` (6), `accounts_role` (4), `accounts_accessstate_roles` (5), `accounts_event` (13), `accounts_seedreceipt` (2), `django_session` (3), `auth_permission` (8), `django_content_type` (10), `django_migrations` (7)
- **Empty (5):** `auth_group` (0), `auth_group_permissions` (0), `auth_user_groups` (0), `auth_user_user_permissions` (0), `django_admin_log` (0)
