# Development conventions

Start with [local setup](docs/development.md) and the [configuration reference](docs/configuration.md). Use Python 3.12, Node 22 and PostgreSQL 16. The editor rules live in .editorconfig and Python checks in pyproject.toml.

## Where a change belongs

| Kind of change | Location |
|---|---|
| Credentials, storage endpoints and deployment differences | Runtime environment, parsed in config/environment.py or the storage settings |
| Stable technical constants | Named values in the owning module, with units in names where relevant |
| Finite domain states | Django choices or a typed enum in the relevant domain |
| Editable organizational policy | Permission-controlled, versioned records with effective dates and source references |
| Personal display preferences | Shared [theme system](docs/design-system.md) |
| Display text | Templates or translation catalogs |

Avoid scattered environment reads, duplicated magic values and a global miscellaneous constants file. Keep administrator-editable rules separate from deploy-time settings. Validate input at the boundary and enforce durable invariants with database constraints.

## Implementing changes

- Group features into Django apps by responsibility. Keep HTTP views small. Put multi-record operations in explicit functions and use atomic transactions for related writes. Schedule external side effects after commit.
- Enforce authorization on the server, including searches, exports and file access. Test a denied action as well as the successful path. Use timezone-aware timestamps and decimal types for exact quantities and currency.
- Follow Python snake_case, class PascalCase and uppercase constant names. Type public service parameters and return values. Name migrations descriptively and commit them with their model changes.
- Use the shared base template, semantic color variables and accessible native controls. Test keyboard use, small screens and both color modes.
- Log useful event names and outcomes. Exclude credentials, cookies, raw requests, sensitive identifiers and document contents. Keep audit history separate from diagnostic logs.
- Update dependency inputs and lock files together. Explain new dependencies. Keep test data synthetic and development credentials separate from hosted services.

## Before merging

1. Use a focused branch for review. Describe the change, user impact and verification. Record significant architecture choices in the [decision log](docs/decisions/README.md).
2. Run `make check` from the activated development environment. Use `make format` for Python formatting and review the diff. Run browser checks for interface changes.
3. Check migration compatibility and document rollback for deployment changes. Review new files and staged changes for secrets before committing.

Pushes to main run Python lint and formatting checks alongside Render deployment. Run [full checks](docs/render-setup.md#release-checks) on pull requests and at review milestones. Use pull requests to review checks before merging. No branch protection is configured by these files.
