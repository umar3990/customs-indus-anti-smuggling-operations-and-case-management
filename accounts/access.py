from dataclasses import dataclass

from .models import Role


@dataclass(frozen=True)
class Access:
    technical: bool
    office: str
    roles: tuple[Role, ...]

    @property
    def directory(self):
        return self.technical or any(role.directory_read for role in self.roles)

    @property
    def audit(self):
        return self.technical or any(role.audit_read for role in self.roles)
