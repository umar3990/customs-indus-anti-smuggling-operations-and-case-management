from dataclasses import dataclass

from .models import Role


@dataclass(frozen=True)
class Access:
    technical: bool
    office: str
    roles: tuple[Role, ...]
    posting: object | None = None

    @property
    def directory(self):
        return self.technical or any(role.directory_read for role in self.roles)

    @property
    def audit(self):
        return self.technical or any(role.audit_read for role in self.roles)

    @property
    def manage_units(self):
        return self.technical or any(role.network_manage for role in self.roles)

    @property
    def all_units(self):
        return self.manage_units or any(role.network_read for role in self.roles)

    @property
    def organization(self):
        return self.all_units or self.posting is not None

    @property
    def shift_manager(self):
        return self.technical or any(role.shift_manage for role in self.roles)

    @property
    def shift_coordinator(self):
        return self.shift_manager or any(role.shift_coordinate for role in self.roles)

    @property
    def shift_hq(self):
        return self.shift_coordinator or any(role.shift_read for role in self.roles)

    @property
    def shift_reporter(self):
        return bool(
            self.posting
            and self.posting.unit.kind in ("DES", "MES")
            and (
                self.posting.duty in ("lead", "mis")
                or any(role.shift_submit for role in self.roles)
            )
        )

    @property
    def shifts(self):
        return (
            self.shift_hq or self.shift_reporter or bool(self.posting and self.posting.duty == "dc")
        )

    @property
    def case_reader(self):
        return any(role.case_read for role in self.roles)

    @property
    def control_view(self):
        return self.command_view or any(role.control_read for role in self.roles)

    @property
    def command_view(self):
        return self.all_units and self.case_reader and self.shift_hq

    @property
    def case_clearance(self):
        return any(role.case_restricted for role in self.roles)

    @property
    def intake(self):
        return bool(
            self.posting
            and self.posting.unit.kind in ("DES", "MES")
            and self.posting.duty in ("lead", "inspection", "mis")
        )

    @property
    def cases(self):
        return self.case_reader or self.intake or bool(self.posting and self.posting.duty == "dc")

    @property
    def custodian(self):
        return bool(
            self.posting
            and self.posting.unit.kind in ("WAREHOUSE", "PORT")
            and self.posting.duty == "custody"
        )

    @property
    def custody_hq(self):
        return self.shift_coordinator or self.case_reader

    @property
    def custody(self):
        return (
            self.custodian
            or self.intake
            or self.custody_hq
            or bool(self.posting and self.posting.duty == "dc")
        )
