from enum import Enum
from typing import Dict, Set


class RoleName(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMINISTRATOR = "administrator"
    OPERATIONS_MANAGER = "operations_manager"
    MARKETING_MANAGER = "marketing_manager"
    SALES_MANAGER = "sales_manager"
    TEAM_MEMBER = "team_member"


ROLE_DISPLAY_NAMES: Dict[str, str] = {
    RoleName.SUPER_ADMIN.value: "Super Admin",
    RoleName.ADMINISTRATOR.value: "Administrator",
    RoleName.OPERATIONS_MANAGER.value: "Operations Manager",
    RoleName.MARKETING_MANAGER.value: "Marketing Manager",
    RoleName.SALES_MANAGER.value: "Sales Manager",
    RoleName.TEAM_MEMBER.value: "Team Member",
}

ALL_PERMISSIONS: Set[str] = {
    "users:read",
    "users:write",
    "settings:read",
    "settings:write",
    "integrations:read",
    "integrations:write",
    "campaigns:read",
    "campaigns:write",
    "campaigns:run",
    "markets:read",
    "markets:write",
    "icp:read",
    "icp:write",
    "companies:read",
    "companies:write",
    "leads:read",
    "leads:write",
    "outreach:read",
    "outreach:write",
    "outreach:approve",
    "outreach:send",
    "conversations:read",
    "conversations:write",
    "meetings:read",
    "meetings:write",
    "handoffs:read",
    "handoffs:write",
    "agents:read",
    "agents:manage",
    "analytics:read",
    "revenue:write",
    "audit:read",
}

ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    RoleName.SUPER_ADMIN.value: set(ALL_PERMISSIONS),
    RoleName.ADMINISTRATOR.value: set(ALL_PERMISSIONS),
    RoleName.OPERATIONS_MANAGER.value: {
        "users:read",
        "settings:read",
        "integrations:read",
        "campaigns:read",
        "campaigns:write",
        "campaigns:run",
        "markets:read",
        "markets:write",
        "icp:read",
        "icp:write",
        "companies:read",
        "companies:write",
        "leads:read",
        "leads:write",
        "outreach:read",
        "outreach:write",
        "outreach:approve",
        "outreach:send",
        "conversations:read",
        "conversations:write",
        "meetings:read",
        "meetings:write",
        "handoffs:read",
        "handoffs:write",
        "agents:read",
        "agents:manage",
        "analytics:read",
        "revenue:write",
        "audit:read",
    },
    RoleName.MARKETING_MANAGER.value: {
        "campaigns:read",
        "campaigns:write",
        "campaigns:run",
        "markets:read",
        "markets:write",
        "icp:read",
        "icp:write",
        "companies:read",
        "companies:write",
        "leads:read",
        "leads:write",
        "outreach:read",
        "outreach:write",
        "outreach:approve",
        "outreach:send",
        "conversations:read",
        "agents:read",
        "analytics:read",
    },
    RoleName.SALES_MANAGER.value: {
        "campaigns:read",
        "markets:read",
        "icp:read",
        "companies:read",
        "leads:read",
        "leads:write",
        "outreach:read",
        "outreach:approve",
        "outreach:send",
        "conversations:read",
        "conversations:write",
        "meetings:read",
        "meetings:write",
        "handoffs:read",
        "handoffs:write",
        "agents:read",
        "analytics:read",
        "revenue:write",
    },
    RoleName.TEAM_MEMBER.value: {
        "campaigns:read",
        "campaigns:write",
        "markets:read",
        "markets:write",
        "icp:read",
        "icp:write",
        "companies:read",
        "companies:write",
        "leads:read",
        "leads:write",
        "outreach:read",
        "outreach:write",
        # Note: Team Members cannot approve or send external outreach!
        "conversations:read",
        "conversations:write",
        "meetings:read",
        "meetings:write",
        "handoffs:read",
        "agents:read",
        "analytics:read",
    },
}


def has_permission(role_name: str, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role_name, set())
    return permission in perms
