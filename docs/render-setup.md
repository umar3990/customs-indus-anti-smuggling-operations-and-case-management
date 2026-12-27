# Existing Render Blueprint

The existing Singapore Docker service **indus-as-cms** and Postgres **customs-indus-cms-db** share one [Blueprint](../render.yaml). Keep both resources. The Blueprint supplies DATABASE_URL through the internal connection string and generates SECRET_KEY on initial creation. Keep external database access blocked. No GitHub database credentials or deploy hook are required.

## One-time repair

The failed release built successfully and exited 127 because the shell tried to execute a quoted command as one program. The Dockerfile now owns startup.

1. In GitHub Actions enable **Project checks**. In the existing Render Blueprint check branch **main** and path **render.yaml**. For the first sync after the dashboard renames, temporarily turn off Blueprint auto-sync and review the proposed changes after pushing. Use the existing Blueprint only. Stop if Render proposes creating, replacing or deleting resources or changing plans.
2. Use **Manual sync** on the existing Blueprint after checks pass. In web service Settings → Deploy clear **Docker Command** if the old override remains. Leave **Pre-Deploy Command** empty. Verify **On Commit**, one instance and **/health/**. Enable Blueprint auto-sync for future changes.
3. Compare the deployed commit in Events with GitHub. If necessary deploy the latest passing commit once. Confirm [health](https://customs-indus-demo.onrender.com/health/) returns Ready and [home](https://customs-indus-demo.onrender.com/) opens sign-in. Check logs for migrations and Gunicorn. No account is created without explicit setup passwords. Local accounts stay local.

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

On pushes to main, Render starts deployment immediately and GitHub runs only `make lint`. A failed check does not block deployment. Check Render Events and GitHub Actions separately. See the [deployment decision](decisions/0002-demo-deploys.md).

Pull requests automatically run the full suite. At each review milestone use **GitHub → Actions → Project checks → Run workflow** for the branch under review. Confirm the run matches the reviewed commit and record the result. If a passing full run already covers the same revision, reuse it.

The full suite runs `make check`, builds the image, verifies startup fails with an unreachable database, then starts against disposable PostgreSQL, checks migrations and readiness, creates a synthetic user, restarts and tests sign-in.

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
