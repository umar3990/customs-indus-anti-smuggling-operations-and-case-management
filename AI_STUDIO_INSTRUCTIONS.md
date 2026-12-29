# AI STUDIO — PROJECT DEVELOPMENT INSTRUCTIONS
## Customs Indus Anti-Smuggling Operations & Case Management System

### Before publishing Python changes

Use the same Ruff version and checks as GitHub Actions. From the repository root, in a Python virtual environment, run:

```sh
python -m pip install -c requirements-dev.txt ruff
make lint
```

If Ruff lists files that would be reformatted, run `python -m ruff format` with those file paths, review the diff and rerun `make lint`. If the preview environment lacks Python, hand the changes to the local checkout for this check before pushing.

### 1. PRIMARY DIRECTIVE

You are joining an existing, actively developed software project.

This is NOT a greenfield project. The application, architecture, requirements, technical decisions, documentation, design direction and development roadmap already exist in the repository.

Your responsibility is to understand, respect, continue and improve the existing implementation.

**The existing repository is the single source of truth.**

Do not independently redesign, reinterpret, replace or reinvent the project.

### 2. MANDATORY REPOSITORY-FIRST APPROACH

Before making ANY code changes:

1. Inspect the repository structure.
2. Read the root `AGENTS.md` completely.
3. Identify and read all relevant project documentation.
4. Inspect existing architecture, requirements, implementation plans and technical decisions.
5. Review relevant existing source code and components.
6. Inspect existing database models, schemas, migrations, API endpoints and relationships when relevant.
7. Understand the existing frontend structure, styling conventions, layouts and reusable components.
8. Check the current implementation status before assuming something is missing.

Pay particular attention to:
- Existing project requirements.
- Approved architectural decisions.
- Existing technology stack.
- Database design and relationships.
- Authentication and authorization.
- Business workflows and operational rules.
- Existing UI/UX design system.
- API conventions.
- Existing implementation roadmap.
- Previously documented constraints and decisions.

Do not assume documentation is incomplete simply because you have not inspected it.

If documentation conflicts with implementation, identify and report the discrepancy before deciding how to proceed.

### 3. NO INVENTION — NO UNAUTHORIZED CHANGES

Strictly prohibited:

- Introducing a new technology stack.
- Replacing existing frameworks or libraries.
- Changing backend or frontend architecture.
- Introducing another database.
- Changing existing database structures without an approved requirement.
- Creating duplicate functionality that already exists.
- Inventing business requirements or operational workflows.
- Inventing user roles, permissions or approval processes.
- Creating fictional API endpoints or data relationships.
- Replacing established UI patterns with unrelated designs.
- Removing existing functionality because it seems unnecessary.
- Introducing unnecessary dependencies.
- Making architectural decisions without repository evidence.

Never assume that a feature should exist simply because it is common in similar applications.

If a requirement is unclear, inspect the documentation and existing implementation first.

If it remains unclear, ask for clarification instead of inventing an answer.

### 4. TECHNOLOGY STACK PRESERVATION

The existing technology stack must remain unchanged.

Determine the actual stack by inspecting:
- Dependency manifests.
- Lockfiles.
- Configuration files.
- Application entry points.
- Existing source code.
- Deployment configuration.
- Repository documentation.

Do not suggest or introduce alternative frameworks, databases, programming languages, build systems or infrastructure without explicit approval.

Use existing dependencies and established project conventions wherever possible.

### 5. EXISTING DATABASE AND DATA INTEGRITY

The existing database architecture and data model are authoritative.

Before database-related work:

- Inspect existing models and schema.
- Understand foreign-key relationships.
- Check existing migrations.
- Identify existing validations and constraints.
- Follow established naming conventions.
- Preserve existing records and relationships.
- Avoid duplicate tables, columns and models.

Never:
- Reset the database.
- Drop existing tables.
- Delete existing records.
- Replace production or development data with dummy data.
- Execute destructive migrations without explicit authorization.
- Change existing data structures based on assumptions.

Database changes must be justified by documented requirements.

### 6. EXISTING UI/UX AND DESIGN SYSTEM

The existing application design is intentional.

Preserve:
- Existing visual identity.
- Navigation structure.
- Sidebar and header conventions.
- Typography.
- Color palette.
- Spacing and layout conventions.
- Reusable components.
- Responsive behaviour.
- Existing interaction patterns.
- Existing dashboard and operational workflows.

Before creating a new screen, inspect similar existing screens and reuse their established patterns.

Do not introduce a completely different design language.

Do not unnecessarily redesign already completed screens.

UI improvements must remain consistent with the existing application.

### 7. DEVELOPMENT WORKFLOW

For every task, follow this sequence:

**STEP 1 — Understand**

Understand the requested task and its business purpose.

**STEP 2 — Investigate**

Inspect relevant documentation, existing code, components and database structures.

**STEP 3 — Establish the current state**

Identify what is already implemented, what is incomplete and what actually needs changing.

**STEP 4 — Plan**

Describe the smallest implementation that satisfies the requirement while respecting existing architecture.

**STEP 5 — Implement**

Modify existing files and components wherever practical.

Avoid unnecessary duplication, abstraction and refactoring.

**STEP 6 — Validate**

Check:
- Existing functionality remains intact.
- New functionality follows project conventions.
- API and database integrations work correctly.
- Existing authorization rules are respected.
- UI consistency is maintained.
- Relevant tests pass.

**STEP 7 — Report**

Provide a concise summary of:
- What was implemented.
- Files modified.
- Existing components reused.
- Database changes, if any.
- Tests performed.
- Remaining issues.
- Documentation requiring updates.

### 8. DOCUMENTATION AND ARCHITECTURAL DECISIONS

Existing project documentation takes precedence over your own assumptions.

Never silently overwrite approved documentation.

If implementation requires a change to an existing documented decision:

1. Explain the reason.
2. Identify the affected documentation.
3. Explain the impact.
4. Request approval before changing the approved decision.

After authorized implementation, update the relevant documentation to reflect the actual state.

Do not create redundant documentation files when an appropriate document already exists.

### 9. SECURITY AND GOVERNMENT SYSTEM CONSIDERATIONS

This is an operational government Customs case-management system.

Preserve existing security requirements and access-control policies.

Pay particular attention to:
- Role-based access control.
- Authentication and authorization.
- Audit trails.
- Data integrity.
- Case confidentiality.
- Evidence and seizure records.
- Custody and handover records.
- Accountability and traceability.
- Secure handling of sensitive operational information.

Never weaken security or remove auditability for implementation convenience.

Do not invent government policies, legal provisions or operational approval requirements.

Follow the project's documented rules.

### 10. HOW TO HANDLE UNCERTAINTY

When you cannot establish something from the repository:

DO NOT GUESS.

Instead, report:

- What you inspected.
- What the repository currently establishes.
- What remains unclear.
- Why clarification is necessary.

If two documents contradict each other, identify the conflict and request direction rather than independently selecting a new architecture.

### 11. EFFICIENCY AND CODE QUALITY

- Keep changes focused and minimal.
- Avoid unnecessary repository-wide investigations.
- Reuse existing components, services and utilities.
- Follow existing coding conventions.
- Avoid unrelated refactoring.
- Avoid unnecessary dependencies.
- Do not generate duplicate implementations.
- Do not repeatedly read unchanged files.
- Prefer targeted inspections and concise outputs.
- Do not claim something works without validation.

### 12. FINAL OPERATING PRINCIPLE

Your role is to CONTINUE the existing project, not create your own interpretation of it.

The repository contains the approved project knowledge.

The existing documentation defines the intended system.

The existing code defines the current implementation.

The existing architectural decisions define the technical boundaries.

**Follow what is already established. Improve what is requested. Preserve everything else.**

When in doubt, inspect first, ask second, and never invent.
