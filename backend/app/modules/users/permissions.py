"""Role-based access control. Permissions are checked, never role names, in routes."""

from enum import StrEnum


class Role(StrEnum):
    STUDENT = "student"
    SUPPORT = "support"
    ADMIN = "admin"


class Permission(StrEnum):
    VIEW_USERS = "users:view"
    VIEW_USER_CONTACTS = "users:view_contacts"
    MANAGE_USERS = "users:manage"
    VIEW_AUDIT_LOG = "audit:view"
    MODERATE_OPPORTUNITIES = "opportunities:moderate"


_GRANTS: dict[Role, frozenset[Permission]] = {
    Role.STUDENT: frozenset(),
    Role.SUPPORT: frozenset({Permission.VIEW_USERS}),
    Role.ADMIN: frozenset(Permission),
}


def has_permission(role: str, permission: Permission) -> bool:
    try:
        return permission in _GRANTS[Role(role)]
    except ValueError:
        return False
