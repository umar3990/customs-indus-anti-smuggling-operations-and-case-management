# Shared application standards

For a new screen, start with the [component registry](component-registry.md), [data standards](data-standards.md) and the authorized increment. Extend an existing component when another screen needs the same behavior. Keep domain decisions in the relevant increment.

## S01 — Forms and feedback

- Use officer-facing headings, descriptive actions, visible labels, required indicators and page help. Keep warnings visible. Preserve valid input on validation failure except credentials and file inputs. Provide a field error and a summary that users can reach by keyboard.
- Use one primary submit action per task. Describe the affected record and consequence before deactivation, transfer, privilege changes, approval or reversal. Cancel receives focus first. Verify Escape, cancel and confirmation. A preview with explicit confirmation can fulfill this purpose.
- Use Django messages for success, warning and failure. Pending feedback reduces repeat clicks. Enforce permissions and transaction integrity independently of JavaScript. Use domain constraints or idempotent writes for duplicate-sensitive operations.

## S02 — Lists

- Scope the queryset before searching, counting or ordering. Allow only reviewed search fields and sort keys. Include a stable tie breaker. Preserve filters and size through navigation. Clearing controls restores the original list. Use a meaningful empty state and a way back from a search with no matches.
- Use responsive tables for comparable records. Use chronological lists for events and independent pagination for separate detail sections. Never expose hidden records through counts, labels or exports.
- Test narrow and wide layouts, both themes, keyboard interaction, empty and populated results, invalid parameters, authorized and denied paths.

## S03 — Presentation

Use shared formatters for human-readable dates, quantities and PKR. Label statuses in words. Keep error responses generic and retain the correct HTTP status. Session expiry returns to sign-in. Use the [design system](design-system.md) for identity, layout and accessibility.

## Deferred shared capabilities

| Area | Implement with the first authorized use | Acceptance to include then |
| --- | --- | --- |
| S04 | Record detail, history and timeline | Show stable identifiers, authorized actions, events with actor and time, and the reason for corrections. Verify history remains intact. |
| S05 | Documents, evidence and approvals | Test access to files, version and integrity checks, custody history, approver authority, rejection and resubmission. Verify applicable sources first. |
| S06 | Print, reports, exports and identifiers | Match filtered totals and permitted fields, test print and export output, and resolve identifiers only within authorized scope. |

These are reuse points in the [increment tracker](increments.md). They do not authorize workflows, define legal deadlines or replace the master plan.

### Workspace breadcrumbs

Officers need a predictable way back from a direct link. Every signed-in workspace page below Home offers Home. Child pages also link to the visible parent section. Restricted password screens expose neither link. Links open the default view and do not save form edits.

Verify in the browser by reloading a child URL, following the parent and then Home, checking narrow and wide layouts in both themes and confirming the trail ends at Home.
