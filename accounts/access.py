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
