"""Reject an owned proposal without changing business records."""

from uuid import UUID, uuid4

from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.enums import PendingActionStatus
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound
from app.domain.services.pending_action_policy import PendingActionPolicy


class RejectPendingAction:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def execute(self, action_id: UUID, customer_id: UUID, session_id: UUID) -> None:
        async with self._factory() as uow:
            action = await uow.pending_actions.get_owned(action_id, customer_id, session_id)
            if action is None:
                raise ResourceNotFound("Pending action was not found.")
            if not PendingActionPolicy.can_reject(action.status):
                raise InvalidBusinessData("Pending action is no longer rejectable.")
            updated = PendingActionStatus.REJECTED
            from dataclasses import replace

            await uow.pending_actions.save(replace(action, status=updated))
            await uow.audit_events.append(
                uuid4(),
                session_id,
                "pending_action_rejected",
                "pending_action",
                action.id,
                "rejected",
                {},
            )
            await uow.commit()
