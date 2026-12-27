# Existing Render Blueprint

## December development reset

The owner authorized a single replacement without backup on the named Render development service and local i01. The December release supersedes the legacy login instructions below for these targets. The existing APP_MASTER_KEY must match the sealed batch. No additional credential setting or public database access is required.

On startup after migrations, `config.review_release` checks demo mode, exact service ID, hostname and database name, decrypts only password hashes and uses an advisory lock. In a single transaction it replaces application records, accounts, sessions, admin history and evidence, preserving schema, permissions and migration history. A failure rolls the replacement back. The `indus-review-20261227` receipt prevents replay. Never delete that receipt. Do not apply this procedure to production or copy private registers. Retire the reset path after hosted verification.

See [handoff](handoff.md#december-review) for sign-in, outstanding scope and post-deploy checks. The same synthetic profiles and scenarios are generated independently. Runtime timestamps, document hashes, UUIDs and shift windows can differ. Password changes never propagate between databases.


The existing Singapore Docker service **indus-as-cms** and Postgres **customs-indus-cms-db** share one [Blueprint](../render.yaml). Keep both resources. The Blueprint supplies DATABASE_URL through the internal connection string and generates SECRET_KEY on initial creation. Keep external database access blocked. GitHub Actions triggers deployment using a repository secret; no database credentials belong in GitHub.

## One-time repair

The failed release built successfully and exited 127 because the shell tried to execute a quoted command as one program. The Dockerfile now owns startup.

1. In GitHub Actions enable **Project checks**. In the existing Render Blueprint check branch **main** and path **render.yaml**. For the first sync after the dashboard renames, temporarily turn off Blueprint auto-sync and review the proposed changes after pushing. Use the existing Blueprint only. Stop if Render proposes creating, replacing or deleting resources or changing plans.
2. Follow [GitHub-triggered deployment](#github-triggered-deployment) to rotate the hook and add the GitHub secret. Use **Manual sync** on the existing Blueprint. In web service Settings → Deploy clear **Docker Command** if the old override remains. Leave **Pre-Deploy Command** empty. Verify auto-deploy is **Off**, one instance and **/health/**. Enable Blueprint auto-sync for future changes.
3. A successful **Project checks** run after a push to `main` triggers **Deploy to Render** for that commit. Use **Actions → Deploy to Render → Run workflow** to retry after adding or rotating the secret. Check the workflow result and compare the deployed commit in Render Events with GitHub. Confirm [health](https://customs-indus-demo.onrender.com/health/) returns Ready and [home](https://customs-indus-demo.onrender.com/) opens sign-in. Check logs for migrations and Gunicorn. No account is created without explicit setup passwords. Local accounts stay local.

## GitHub-triggered deployment

The [Deploy to Render workflow](../.github/workflows/render-deploy.yml) sends a POST request after **Project checks** succeeds for a push to `main`. It requests the exact checked commit. `render.yaml` disables Render's built-in commit trigger so one push cannot launch competing builds. The hook URL is a credential; never store it in the repository or a tracked environment file.

1. In Render **indus-as-cms → Settings → Deploy**, regenerate the deploy hook. The previously displayed hook was pasted into chat and must not be reused.
2. In GitHub **Settings → Secrets and variables → Actions → New repository secret**, add `RENDER_DEPLOY_HOOK_URL` and paste the newly generated Render URL directly into the secret value.
3. For a retry, open **Actions → Deploy to Render → Run workflow** on `main`. A failed workflow reports a missing or invalid secret without printing its value.
4. Verify the deployment in Render Events by matching the commit SHA, then check `/health/` and the application route. A successful hook request only confirms that Render accepted the deploy request.

## One-time encrypted setup (I05a)

For this optional demo batch use the existing service **indus-as-cms → Environment**. Store the private key and temporary logins in a password manager. Keep them out of Git, screenshots and chat.

1. Set `APP_MASTER_KEY` to the single line inside the original operator’s local `.local/render-secrets/APP_MASTER_KEY.txt`. Keep the existing Django SECRET_KEY. Do not set the legacy bootstrap variables alongside this method.
2. After deploying I05a use **Save and deploy** and check for **Demo setup applied**. Keep this variable for future encrypted demo batches. Docker unsets it before serving web traffic.
3. Use the corresponding entries in `.local/render-secrets/i05a-01-logins.txt` only for newly created accounts. Existing users retain their passwords. Replace temporary passwords at first login. Check the branded directory and activity log. Never clear an existing database to repeat setup.

The [seed matrix](I05a.md) describes access and official terminology. The admin is created only when no superuser or conflicting admin username exists. A pre-existing role or username skips that fictional account. A receipt prevents replay after successful provisioning, including skipped entries. Use the live UI for subsequent corrections. A missing or invalid key skips this batch. If lost, use a fresh key pair for future batches and update Render. Existing passwords are unaffected.

## First demo login

For manual setup without I05a, if an administrator already exists, **no new Render settings are needed**. Open the application home page, sign in again after I02 and use **Account management** to manage officers.

For the first administrator only, including an existing database with officers but no superuser, follow these steps.

1. In **indus-as-cms → Environment** set only `DEMO_ADMIN_PASSWORD` to a fresh random password of at least 20 characters. Leave `DEMO_OFFICER_PASSWORD` absent. Save and deploy. Keep Docker Command empty.
2. Check for **Demo administrator created** in startup logs. Sign in as `admin` on the application home page. Replace the temporary password when prompted. Store the new password privately.
3. Remove the setup variable and redeploy. Confirm the new password still works. Subsequent pushes need no setup passwords.

Startup never promotes or overwrites a user. A reserved username collision or an existing superuser, even disabled, blocks provisioning. Seek administrator recovery through the service owner in that case. Never clear the database. A legacy two-password configuration still creates `admin` and `demo.officer` only on an empty database. Remove both variables after setup. [Render environment settings](https://render.com/docs/configure-environment-variables) · [Django password storage](https://docs.djangoproject.com/en/5.2/topics/auth/passwords/).

## Release data

For each increment identify what a fresh deployment needs before the live UI can manage it. Commit non-sensitive defaults and required reference rows using versioned Django migrations with stable identifiers. Preserve existing operator changes and inactive records. Test empty database setup, upgrade and restart. Never seed unverified official rules or copy a developer database.

I02 requires the accounts schema and a first administrator. Migrations create the schema and access state is initialized as needed. There are no additional reference rows. Ordinary users belong in Account management. Local browser-test users stay local. Keep Django SECRET_KEY independent of account credentials. No reversible password store or decryption key is needed.

## Release checks

On pushes to `main`, GitHub runs the lightweight `Project checks` lint job. After it succeeds, the [Deploy to Render workflow](#github-triggered-deployment) requests the exact commit through the Render deploy hook. Render's built-in commit trigger is off to prevent duplicate builds. A failed lint check does not deploy. Check Render Events and GitHub Actions separately. See [decision 0005](decisions/0005-github-render-deploy-hook.md).

Pull requests automatically run the full suite. At each review milestone use **GitHub → Actions → Project checks → Run workflow** for the branch under review. Confirm the run matches the reviewed commit and record the result. If a passing full run already covers the same revision, reuse it.

The full suite runs `make check`, builds the image, verifies startup fails with an unreachable database, then starts against disposable PostgreSQL, checks migrations and readiness, creates a synthetic user, restarts and tests sign-in.

### I75 Collector and Control Room reporting

I75 adds accounts migration `0009_role_control_read` and cases migration `0003_vehicle_value`. Fresh and populated databases receive additive schema updates at normal startup. No seed rows, operator-only accounts, new credentials, master key or private provisioning are required. Collector dashboard access is derived from existing network, case and shift grants; the optional Control Room grant is managed in Roles and permissions. Do not reset or copy a local database. Confirm the deployed commit and `/health/` separately; publication alone does not verify hosted access or data.

Each start applies pending committed migrations. Include future Django apps and migration files in both the Docker build context and image. Keep schema changes compatible with the previous release during rollout. Code rollback does not reverse migrations. Back up before destructive changes. Keep one web instance while migrations run on startup.

Use synthetic data only. Free web storage is ephemeral. The current free database expires **25 January 2027**. Upgrade before expiry for continuity and update the Blueprint plan to match any approved paid plan.

[Automatic deploys](https://render.com/docs/deploys) · [Blueprint management](https://render.com/docs/infrastructure-as-code) · [Docker command](https://render.com/docs/docker) · [Free limits](https://render.com/docs/free)

## Organization demonstration

I06–I11 add two migrations and a one-time fictional directory under the existing APP_MASTER_KEY demo setup. A completed I05a receipt is required. Keep the key configured. There are ten synthetic units and ten synthetic people with SIM- identifiers. A collision skips the directory batch. Only original I05a account IDs from the provisioning event are eligible for automatic linkage. Existing roles and grants stay unchanged. Use a technical administrator for the walkthrough. Grant **View all offices and personnel** explicitly for network-wide oversight. Do not use real staff files.

For a local disposable review database after migration run `python manage.py shell -c 'from organization.demo import seed; seed(local=True)'`. This requires APP_ENV=local. The live path never runs on production. Preserve posting tables and history on rollback.

## Reference review

I12–I14 require no new variables. Demo startup stages the bundled public extracts after migrations. Invalid or absent input leaves existing data unchanged. Only reviewed updates to the source files enter the pack. There is no remote feed or automatic authorization of offices.

### I15–I20 shift reporting

The image includes the shifts app. Startup applies accounts migrations 0005–0006 and shifts 0001–0002. Existing demo provisioning with APP_MASTER_KEY and the fictional directory receipt runs the one-time [calendar setup](I15-I20.md#boundaries-and-operation). It grants the provisioned Collector demo role monitoring access and skips sample stations that already have shifts. No new secret, account or worker is needed. Without fictional provisioning use Roles and permissions, Rules and guidance, then Calendar. Check the hosted revision and scoped access separately. For rollback retain the additive tables and columns and restore the previous image. Preserve reporting history before any schema reversal.

### I21–I30 case files

The current branch stores synthetic case originals, later versions and generated review papers in the same PostgreSQL database as the case. No bucket or new secret is required for this batch. Retain the existing database across builds. Startup applies accounts 0007 and cases 0001. Do not reverse these migrations or replace the database to roll back the web image. Local Docker users must keep the database volume. See [storage decision 0004](decisions/0004-case-storage.md).

The [Render free tier](https://render.com/docs/free) limits PostgreSQL to 1 GB and expires free databases after 30 days. Check the database dashboard for the actual date and available space. Upgrade or migrate before expiry. A database backup must include case binaries. Keep exports out of Git and verify an isolated restore by comparing original and downloaded digests. Retention after database expiry or deletion is not provided by the application.

The existing demo provisioning path seeds missing illustrative goods categories and units once and grants the previously provisioned demo Collector role case reading. Existing lookup values are preserved. The posted demo Sub-Inspector can enter field cases. For paper entry, create an individual fictional MIS account in Account management and link its profile to the fictional MIS officer under Personnel. Without demo provisioning configure the roster, individual logins and lookups through the portal.

Hosted check after an authorized push — upload a small synthetic file, save its digest and URL, restart or redeploy the same service against the same database, download after signing in, compare the digest and verify a second station is denied. Do not claim hosted durability until verified.

### Earlier named training profiles (superseded on the development service)

After migrations, the existing encrypted demo startup runs the one-time `presentation-01` refresh after intake seeding. No new secret is needed. Eligible original accounts become `ahsan.siddiqui` and `hamza.farooq`. Previous usernames remain valid at portal sign-in. Passwords, IDs and permissions stay unchanged. Existing names and collisions can prevent renaming. The technical administrator retains the existing login. Never import local accounts or files.

On a disposable local review database with the original directory, intake lookups and linked review accounts, run `python manage.py shell -c 'from organization.presentation import refresh; refresh(local=True)'` once. The local station accounts use `hamza.farooq` and `areeba.khalid`. Review the unsubmitted detention RG/DT/0047 in the case register. The refresh leaves existing evidence and historical snapshots intact.
