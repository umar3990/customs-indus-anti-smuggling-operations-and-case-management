"""Portal section labels, visibility and child routes share one definition."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    label: str
    route: str
    children: tuple[str, ...] = ()
    permission: str = ""


GROUPS = (
    (
        "Workspace",
        (
            Section("Home", "home"),
            Section("Collector dashboard", "command", (), "command_view"),
            Section("Control Room", "command", (), "control_view"),
            Section(
                "Case register",
                "cases",
                (
                    "case-new",
                    "case-detail",
                    "case-tab",
                    "case-download",
                    "case-print",
                    "case-reconcile",
                ),
                "cases",
            ),
            Section(
                "Custody and warehouse",
                "custody",
                (
                    "custody-lookup",
                    "case-packaging",
                    "custody-package",
                    "custody-label",
                    "custody-discrepancy",
                ),
                "custody",
            ),
            Section(
                "Shift reporting",
                "shifts",
                ("shift-detail", "shift-calendar", "shift-rules", "shift-alerts"),
                "shifts",
            ),
            Section(
                "Organization", "network", ("unit", "unit-edit", "unit-create"), "organization"
            ),
            Section(
                "Personnel",
                "roster",
                ("person", "person-edit", "person-create", "roster-import"),
                "organization",
            ),
            Section(
                "References",
                "references",
                ("revisions", "lookups", "lookup", "tariff"),
                "manage_units",
            ),
        ),
    ),
    (
        "Administration",
        (
            Section(
                "Account management",
                "directory",
                (
                    "create",
                    "detail",
                    "assignment",
                    "reset",
                    "presentation-setup",
                    "presentation-snapshot",
                ),
                "directory",
            ),
            Section("Roles and permissions", "roles", ("role",), "technical"),
            Section("Activity log", "activity", permission="audit"),
        ),
    ),
    ("Personal", (Section("My profile", "profile", ("password", "admin-password")),)),
)


def navigation(request):
    access = getattr(request, "access", None)
    if (
        not access
        or request.temporary_password
        or not request.resolver_match
        or request.resolver_match.namespace
    ):
        return {}
    route = request.resolver_match.url_name
    groups = []
    active = None
    for title, sections in GROUPS:
        items = []
        for section in sections:
            if section.permission and not getattr(access, section.permission):
                continue
            label = section.label
            if section.route == "directory" and not access.technical:
                label = "Officer directory"
            item = {"route": section.route, "label": label, "group": title}
            if section.route == "command":
                control = section.permission == "control_view"
                item["query"] = "?view=control" if control else ""
                if route == "command" and control != (request.GET.get("view") == "control"):
                    items.append(item)
                    continue
            if route == section.route or route in section.children:
                item["current"] = "page" if route == section.route else "location"
                active = item
            items.append(item)
        if items:
            groups.append((title, items))
    return {"navigation_groups": groups, "active_section": active}
