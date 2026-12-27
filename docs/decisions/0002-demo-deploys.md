# Deploy the demo on commits to main

**Date** 2026-12-26
**Status** Superseded by [0005](0005-github-render-deploy-hook.md)

## Context

The owner requested faster demo updates while preserving the project's review coverage.

## Options

Waiting for full CI catches failures before deployment but repeats the Docker build on every push. Deploying on commit removes that wait and allows a faulty commit to reach the demo.

## Decision and consequences

Use Render On Commit for main with independent Python lint and formatting checks. Keep focused checks during development and full regression coverage on pull requests and at review milestones. Follow the [release procedure](../render-setup.md#release-checks). Passing checks or deployment never constitutes owner acceptance.

Keep startup migrations and readiness checks. Review migration compatibility before pushing. If a release fails, correct the fault or restore a compatible application revision. Code rollback does not undo schema changes. Revisit the gate before production use.
