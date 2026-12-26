# Shared portal standards

**Date** 2026-12-27
**Status** Implementation authorized, owner review pending

## Context

Portal lists used different controls and repeated rendering logic. Future increments need consistent interactions across officer roles and screen sizes.

## Options

Per-screen controls allow local variation but repeat access-sensitive behavior and tests. Shared Django queries and template fragments reuse the existing stack and allow each screen to define its own scope and sort options.

## Decision and consequences

Apply [S01–S03](../application-standards.md) to existing portal screens. Use the [component registry](../component-registry.md) for future work. Keep role checks and business rules in domain code. Implement S04–S06 alongside their first authorized workflows. Revisit a shared component when an authorized workflow requires a new interaction or measured performance warrants a different query strategy.
