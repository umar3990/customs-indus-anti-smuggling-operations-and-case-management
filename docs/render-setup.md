# Existing Render Blueprint

The existing Singapore Docker service **indus-as-cms** and Postgres **customs-indus-cms-db** share one [Blueprint](../render.yaml). Keep both resources. The Blueprint supplies DATABASE_URL through the internal connection string and generates SECRET_KEY on initial creation. Keep external database access blocked. No GitHub database credentials or deploy hook are required.

## One-time repair

The failed release built successfully and exited 127 because the shell tried to execute a quoted command as one program. The Dockerfile now owns startup.

1. In GitHub Actions enable **Project checks**. In the existing Render Blueprint check branch **main** and path **render.yaml**. For the first sync after the dashboard renames, temporarily turn off Blueprint auto-sync and review the proposed changes after pushing. Use the existing Blueprint only. Stop if Render proposes creating, replacing or deleting resources or changing plans.
2. Use **Manual sync** on the existing Blueprint after checks pass. In web service Settings → Deploy clear **Docker Command** if the old override remains. Leave **Pre-Deploy Command** empty. Verify **On Commit**, one instance and **/health/**. Enable Blueprint auto-sync for future changes.
3. Compare the deployed commit in Events with GitHub. If necessary deploy the latest passing commit once. Confirm [health](https://customs-indus-demo.onrender.com/health/) returns Ready and [home](https://customs-indus-demo.onrender.com/) opens sign-in. Check logs for migrations and Gunicorn. No account is created without explicit setup passwords. Local accounts stay local.

## First demo login

Use this only on an empty user table after deploying the initial account setup. Keep Docker Command empty. No government credentials or shared passwords.

1. Open **indus-as-cms → Environment**. In a password manager generate and save two different random passwords of at least 20 characters. Add both variables together in Render. Set `DEMO_ADMIN_PASSWORD` for `admin` and `DEMO_OFFICER_PASSWORD` for `demo.officer`. Choose **Save and deploy**. Keep values out of GitHub, chat and logs.
2. Check startup logs for **Demo accounts created**. Verify `admin` at [administration](https://customs-indus-demo.onrender.com/admin/) and `demo.officer` in a private window at [sign-in](https://customs-indus-demo.onrender.com/login/). Use the officer for presentations.
3. Remove both setup variables from Render and save and deploy again. Keep the passwords in your password manager. Verify sign-in again. This prevents accidental provisioning on a future empty database.

If setup reports existing users, remove both variables. Use an existing administrator to manage accounts. Never clear the database to repeat setup. For a rejected pair, regenerate both passwords. These variables cannot reset passwords. The [Django validators](https://docs.djangoproject.com/en/5.2/topics/auth/passwords/#django.contrib.auth.password_validation.validate_password) run before either account is saved. See [Render environment settings](https://render.com/docs/configure-environment-variables).

## Release checks

On pushes to main, Render starts deployment immediately and GitHub runs only `make lint`. A failed check does not block deployment. Check Render Events and GitHub Actions separately. See the [deployment decision](decisions/0002-demo-deploys.md).

Pull requests automatically run the full suite. At each review milestone use **GitHub → Actions → Project checks → Run workflow** for the branch under review. Confirm the run matches the reviewed commit and record the result. If a passing full run already covers the same revision, reuse it.

The full suite runs `make check`, builds the image, verifies startup fails with an unreachable database, then starts against disposable PostgreSQL, checks migrations and readiness, creates a synthetic user, restarts and tests sign-in.

Each start applies pending committed migrations. Include future Django apps and migration files in both the Docker build context and image. Keep schema changes compatible with the previous release during rollout. Code rollback does not reverse migrations. Back up before destructive changes. Keep one web instance while migrations run on startup.

Use synthetic data only. Free web storage is ephemeral. The current free database expires **25 January 2027**. Upgrade before expiry for continuity and update the Blueprint plan to match any approved paid plan.

[Automatic deploys](https://render.com/docs/deploys) · [Blueprint management](https://render.com/docs/infrastructure-as-code) · [Docker command](https://render.com/docs/docker) · [Free limits](https://render.com/docs/free)
