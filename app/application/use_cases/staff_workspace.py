"""Role-checked minimal staff read models and handoff transitions."""

from dataclasses import replace
from uuid import UUID

from app.application.actions import StaffHandoffView, StaffOverview, StaffReservationView
from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.audit_event import AuditEvent
from app.domain.entities.staff import StaffPrincipal
from app.domain.enums import HandoffStatus
from app.domain.exceptions import InvalidBusinessData, ResourceNotFound
from app.domain.services.staff_permissions import StaffHandoffPolicy, StaffPermissions


class StaffWorkspace:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def overview(self, principal: StaffPrincipal) -> StaffOverview:
        StaffPermissions.require(principal.role, "overview")
        async with self._factory() as uow:
            counts = await uow.staff.overview()
        return StaffOverview(**counts)

    async def handoffs(
        self, principal: StaffPrincipal, status: str | None = None, limit: int = 100
    ) -> tuple[StaffHandoffView, ...]:
        StaffPermissions.require(principal.role, "handoffs.read")
        if status not in {None, "open", "in_progress", "resolved"}:
            raise InvalidBusinessData("Handoff status filter is invalid.")
        async with self._factory() as uow:
            return tuple(await uow.staff.list_handoffs(status, min(max(limit, 1), 200)))

    async def handoff(self, principal: StaffPrincipal, ticket_id: UUID) -> StaffHandoffView:
        StaffPermissions.require(principal.role, "handoffs.read")
        async with self._factory() as uow:
            ticket = await uow.staff.get_handoff(ticket_id)
        if ticket is None:
            raise ResourceNotFound("Handoff ticket was not found.")
        return ticket

    async def assign_handoff(
        self, principal: StaffPrincipal, ticket_id: UUID, request_id: UUID
    ) -> StaffHandoffView:
        StaffPermissions.require(principal.role, "handoffs.assign")
        async with self._factory() as uow:
            view = await uow.staff.get_handoff(ticket_id, for_update=True)
            if view is None:
                raise ResourceNotFound("Handoff ticket was not found.")
            StaffHandoffPolicy.validate_transition(view.status, HandoffStatus.IN_PROGRESS.value)
            await uow.staff.save_handoff(ticket_id, HandoffStatus.IN_PROGRESS.value, principal.id)
            await uow.audit_events.append(
                request_id,
                None,
                "staff.handoff.assign",
                "handoff_ticket",
                ticket_id,
                "allowed",
                {"staff_id": str(principal.id)},
                actor_staff_id=principal.id,
            )
            await uow.commit()
            return replace(view, status="in_progress", assigned_staff_id=principal.id)

    async def resolve_handoff(
        self, principal: StaffPrincipal, ticket_id: UUID, request_id: UUID
    ) -> StaffHandoffView:
        StaffPermissions.require(principal.role, "handoffs.resolve")
        async with self._factory() as uow:
            view = await uow.staff.get_handoff(ticket_id, for_update=True)
            if view is None:
                raise ResourceNotFound("Handoff ticket was not found.")
            StaffHandoffPolicy.validate_transition(view.status, HandoffStatus.RESOLVED.value)
            await uow.staff.save_handoff(
                ticket_id, HandoffStatus.RESOLVED.value, view.assigned_staff_id or principal.id
            )
            await uow.audit_events.append(
                request_id,
                None,
                "staff.handoff.resolve",
                "handoff_ticket",
                ticket_id,
                "allowed",
                {"staff_id": str(principal.id)},
                actor_staff_id=principal.id,
            )
            await uow.commit()
            return replace(
                view, status="resolved", assigned_staff_id=view.assigned_staff_id or principal.id
            )

    async def reservations(
        self, principal: StaffPrincipal, query: str | None, limit: int = 100
    ) -> tuple[StaffReservationView, ...]:
        StaffPermissions.require(principal.role, "reservations.read")
        async with self._factory() as uow:
            return tuple(await uow.staff.list_reservations(query, min(max(limit, 1), 200)))

    async def reservation(
        self, principal: StaffPrincipal, reservation_id: UUID
    ) -> StaffReservationView:
        StaffPermissions.require(principal.role, "reservations.read")
        async with self._factory() as uow:
            reservation = await uow.staff.get_reservation(reservation_id)
        if reservation is None:
            raise ResourceNotFound("Reservation was not found.")
        return reservation

    async def activity(self, principal: StaffPrincipal, limit: int = 100) -> tuple[AuditEvent, ...]:
        StaffPermissions.require(principal.role, "activity.read")
        async with self._factory() as uow:
            return tuple(await uow.staff.list_activity(min(max(limit, 1), 200)))
