"""Reviewed fictional demo roles. Sources and boundaries are in docs/I05a.md."""

BATCH = "i05a-01"
ROLES = {
    "demo.collector": ("Collector (demo)", True, True),
    "demo.subinspector": ("Sub-Inspector (demo)", False, False),
}
USERNAMES = ("admin", *ROLES)
