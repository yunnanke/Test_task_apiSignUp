from __future__ import annotations

from dataclasses import asdict, dataclass

from .models import AccessRule


@dataclass
class PermissionResult:
    allowed: bool
    status: int
    message: str


def get_rule(user, element_code: str):
    if not user:
        return None
    return (
        AccessRule.objects.select_related("element", "role")
        .filter(role=user.role, element__code=element_code)
        .first()
    )


def check_permission(user, element_code: str, action: str, is_owner: bool = False) -> PermissionResult:
    if not user:
        return PermissionResult(False, 401, "Authentication credentials were not provided.")

    rule = get_rule(user, element_code)
    if not rule:
        return PermissionResult(False, 403, "Forbidden.")

    permission_map = {
        "read": rule.can_read_all or (rule.can_read and is_owner),
        "create": rule.can_create,
        "update": rule.can_update_all or (rule.can_update and is_owner),
        "delete": rule.can_delete_all or (rule.can_delete and is_owner),
    }
    if permission_map.get(action):
        return PermissionResult(True, 200, "ok")
    return PermissionResult(False, 403, "Forbidden.")


def serialize_permission_result(result: PermissionResult) -> dict:
    return asdict(result)
