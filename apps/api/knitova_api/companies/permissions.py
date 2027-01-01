"""What each company role may do. The interface repeats this only to hide buttons."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    DESIGNER = "designer"
    TECHNICIAN = "technician"
    VIEWER = "viewer"


class Permission(StrEnum):
    MANAGE_COMPANY = "manageCompany"
    MANAGE_MEMBERS = "manageMembers"
    MANAGE_MACHINES = "manageMachines"
    EDIT_DESIGNS = "editDesigns"
    REVIEW_DESIGNS = "reviewDesigns"
    EXPORT_DESIGNS = "exportDesigns"


ALLOWED: dict[Permission, frozenset[Role]] = {
    Permission.MANAGE_COMPANY: frozenset({Role.OWNER, Role.ADMIN}),
    Permission.MANAGE_MEMBERS: frozenset({Role.OWNER, Role.ADMIN}),
    Permission.MANAGE_MACHINES: frozenset({Role.OWNER, Role.ADMIN}),
    Permission.EDIT_DESIGNS: frozenset({Role.OWNER, Role.ADMIN, Role.DESIGNER}),
    Permission.REVIEW_DESIGNS: frozenset({Role.OWNER, Role.ADMIN, Role.TECHNICIAN}),
    Permission.EXPORT_DESIGNS: frozenset({Role.OWNER, Role.ADMIN, Role.DESIGNER, Role.TECHNICIAN}),
}
