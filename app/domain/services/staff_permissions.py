"""Central staff role and operation policy."""

from app.domain.entities.staff import StaffRole
from app.domain.exceptions import InvalidBusinessData, PermissionDenied


class StaffPermissions:
    READ = frozenset({"overview", "handoffs.read", "reservations.read", "activity.read"})
    OPERATOR = frozenset({"handoffs.assign", "handoffs.resolve"})

    @classmethod
    def allows(cls, role: StaffRole, operation: str) -> bool:
        return operation in cls.READ or (role is StaffRole.OPERATOR and operation in cls.OPERATOR)

    @classmethod
    def require(cls, role: StaffRole, operation: str) -> None:
        if not cls.allows(role, operation):
            raise PermissionDenied("Staff role does not permit this operation.")


class StaffHandoffPolicy:
    @staticmethod
    def validate_transition(current: str, target: str) -> None:
        transitions = {"open": {"in_progress", "resolved"}, "in_progress": {"resolved"}}
        if target not in transitions.get(current, set()):
            raise InvalidBusinessData("Handoff cannot transition to the requested status.")
