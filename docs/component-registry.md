# Portal component registry

| Need | Reuse | Integration |
| --- | --- | --- |
| Page and navigation | templates/workspace.html, config/navigation.py | Extend the workspace block. Register child routes and visibility. Check access in the view. |
| Contextual help | config/page_help.py | Register purpose, action and consequence. Check restricted roles. |
| Form | templates/fields.html | Include inside the form with a bound Django form. Add CSRF and explicit submit actions. |
| Messages and confirmation | templates/feedback.html, static/theme/workspace.js | The shell includes feedback once. Add data-confirm with plain consequence text to a POST submit button. Use the danger class for destructive actions. |
| Search and order | config/lists.py, templates/list_controls.html | Pass an authorized queryset, field lookups and an ordered mapping from public keys to captions and ORM ordering. Return controls to the template. Use extra for optional filter fields. |
| Results | templates/directory.html, templates/network.html | Follow the records table pattern with scoped column headings. Include empty.html with a message on an empty loop. |
| Paging | config/pagination.py, templates/pagination.html | Follow [list pagination](design-system.md#list-pagination). Keep paging forms outside other forms. |
| Status | templates/status.html | Pass active for binary availability. Use explicit labels for other outcomes. |
| Display | config/presentation.py | Use the [data standards](data-standards.md) filters. |
| Errors | templates/error_panel.html | Shared by 403, 404 and 500. Avoid request details and database-dependent content. |

Use shared theme tokens and workspace styles. For a genuinely new reusable behavior, add its location, intended use and a regression test here. Verification examples live in tests/test_standards.py, tests/test_pagination.py and tests/accounts.spec.js.

## Case intake

See [I21–I30](I21-I30.md) for the first S04–S06 use. Reuse cases.services.visible for scoped case reads, cases.files for private versioned originals, and cases.services.packet for marked intake PDFs. Keep permissions in the view and events in the case record. Approved layouts, verification, corrections and lifecycle history remain separate increments.

The workspace breadcrumb uses the permission-filtered parent in `config/navigation.py`. Register child routes there to provide a return link automatically.
