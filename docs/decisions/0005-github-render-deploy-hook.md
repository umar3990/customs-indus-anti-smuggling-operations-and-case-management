# Trigger Render deploys from GitHub Actions

**Date** 2026-12-27
**Status** Accepted

## Context

The owner reported that Render's configured On Commit trigger was not deploying new commits to `main`. I75 was verified on GitHub, but the hosted dashboard route remained unavailable.

## Options

- Keep Render On Commit and add a deploy-hook workflow. This can start duplicate builds.
- Turn off Render's built-in trigger and have GitHub request a deploy after the existing `Project checks` workflow passes.
- Deploy manually from Render for every change.

## Decision and consequences

Use GitHub Actions after a successful `Project checks` run for a push to `main`. Send a POST to the service's Render deploy hook for that exact commit. Turn off Render's built-in auto-deploy in `render.yaml` to avoid racing deployments. Keep the hook only in the GitHub repository secret `RENDER_DEPLOY_HOOK_URL`; never store it in Git, a workflow file, a tracked environment file, or logs. Support manual workflow dispatch for retry after adding or rotating the secret.

The secret must be configured before the workflow can trigger a deploy. The owner must regenerate the hook because the previous URL was pasted into chat, then add the replacement through GitHub repository Actions secrets. A successful hook response means Render accepted the request; verify the deployed commit, `/health/`, and the feature route separately. The workflow runs the current lightweight main-branch checks, not the full regression suite. Deployment and passing checks do not constitute owner acceptance.

Revisit this decision before a supervised pilot or production use. Confirm repository access, secret rotation, deployment logs and rollback procedure with the service owner.
