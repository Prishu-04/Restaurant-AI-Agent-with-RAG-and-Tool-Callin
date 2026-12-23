"""SQLAlchemy repository implementations and domain mapping."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.outbound.persistence.orm_models import (
    AuditEventORM,
    ChatMessageORM,
    ChatSessionORM,
    DemoCustomerORM,
    HandoffTicketORM,
    MenuItemORM,
    OrderORM,
    PendingActionORM,
    ReservationORM,
    StaffSessionORM,
    StaffUserORM,
)
from app.application.actions import StaffHandoffView, StaffReservationView
from app.application.chat import ChatMessage
from app.domain.entities.audit_event import AuditEvent
from app.domain.entities.handoff_ticket import HandoffTicket
from app.domain.entities.menu_item import MenuItem
from app.domain.entities.order import Order
from app.domain.entities.pending_action import PendingAction
from app.domain.entities.reservation import Reservation
from app.domain.entities.staff import StaffRole, StaffSession, StaffUser
from app.domain.enums import (
    FulfillmentType,
    HandoffStatus,
    OrderStatus,
    PendingActionStatus,
    PendingActionType,
    ReservationStatus,
)


class RepositoryBase:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session


class SqlAlchemyMenuRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: MenuItemORM) -> MenuItem:
        return MenuItem(
            id=row.id,
            sku=row.sku,
            name=row.name,
            description=row.description,
            price_minor=row.price_minor,
            currency=row.currency,
            category=row.category,
            is_available=row.is_available,
            allergens=tuple(row.allergens),
            dietary_tags=tuple(row.dietary_tags),
        )

    async def search(
        self,
        query: str | None = None,
        category: str | None = None,
        dietary_tag: str | None = None,
    ) -> list[MenuItem]:
        statement = select(MenuItemORM).order_by(MenuItemORM.name)
        if query:
            statement = statement.where(MenuItemORM.name.ilike(f"%{query.strip()}%"))
        if category:
            statement = statement.where(MenuItemORM.category.ilike(category.strip()))
        if dietary_tag:
            statement = statement.where(
                MenuItemORM.dietary_tags.contains([dietary_tag.strip().lower()])
            )
        result = await self._session.scalars(statement)
        return [self._to_domain(row) for row in result]

    async def get_by_sku(self, sku: str) -> MenuItem | None:
        row = await self._session.scalar(
            select(MenuItemORM).where(MenuItemORM.sku == sku.strip().upper())
        )
        return self._to_domain(row) if row is not None else None


class SqlAlchemySessionRepository(RepositoryBase):
    async def get_customer_id(self, session_id: UUID) -> UUID | None:
        return await self._session.scalar(
            select(ChatSessionORM.demo_customer_id).where(ChatSessionORM.id == session_id)
        )

    async def get_customer_alias(self, customer_id: UUID) -> str | None:
        return await self._session.scalar(
            select(DemoCustomerORM.alias).where(DemoCustomerORM.id == customer_id)
        )


class SqlAlchemyChatMessageRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: ChatMessageORM) -> ChatMessage:
        return ChatMessage(
            row.id, row.session_id, row.role, row.content, row.created_at, dict(row.metadata_json)
        )

    async def add(self, message: ChatMessage) -> None:
        self._session.add(
            ChatMessageORM(
                id=message.id,
                session_id=message.session_id,
                role=message.role,
                content=message.content,
                created_at=message.created_at,
                metadata_json=message.metadata,
            )
        )

    async def list_for_session(self, session_id: UUID, limit: int = 100) -> list[ChatMessage]:
        rows = await self._session.scalars(
            select(ChatMessageORM)
            .where(ChatMessageORM.session_id == session_id)
            .order_by(ChatMessageORM.created_at.desc(), ChatMessageORM.id.desc())
            .limit(max(1, min(limit, 200)))
        )
        return list(reversed([self._to_domain(row) for row in rows]))


class SqlAlchemyOrderRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: OrderORM) -> Order:
        return Order(
            id=row.id,
            order_code=row.order_code,
            customer_id=row.customer_id,
            status=OrderStatus(row.status),
            created_at=row.created_at,
            estimated_ready_at=row.estimated_ready_at,
            fulfillment_type=FulfillmentType(row.fulfilment_type),
        )

    async def get_owned_by_code(self, order_code: str, customer_id: UUID) -> Order | None:
        row = await self._session.scalar(
            select(OrderORM).where(
                OrderORM.order_code == order_code,
                OrderORM.customer_id == customer_id,
            )
        )
        return self._to_domain(row) if row is not None else None


class SqlAlchemyReservationRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: ReservationORM) -> Reservation:
        return Reservation(
            id=row.id,
            reservation_code=row.reservation_code,
            customer_id=row.customer_id,
            customer_alias=row.customer_alias,
            party_size=row.party_size,
            starts_at=row.starts_at,
            status=ReservationStatus(row.status),
            created_at=row.created_at,
        )

    async def get_owned_by_code(
        self, reservation_code: str, customer_id: UUID
    ) -> Reservation | None:
        row = await self._session.scalar(
            select(ReservationORM).where(
                ReservationORM.reservation_code == reservation_code,
                ReservationORM.customer_id == customer_id,
            )
        )
        return self._to_domain(row) if row is not None else None

    async def find_for_availability(self, starts_at: datetime, ends_at: datetime) -> list[int]:
        statement = (
            select(ReservationORM.party_size)
            .where(
                ReservationORM.starts_at < ends_at,
                ReservationORM.starts_at + text("interval '120 minutes'") > starts_at,
                ReservationORM.status == ReservationStatus.CONFIRMED.value,
            )
            .order_by(ReservationORM.starts_at)
        )
        rows = await self._session.scalars(statement)
        return list(rows)

    async def get_owned_by_id(self, reservation_id: UUID, customer_id: UUID) -> Reservation | None:
        row = await self._session.scalar(
            select(ReservationORM)
            .where(ReservationORM.id == reservation_id, ReservationORM.customer_id == customer_id)
            .with_for_update()
        )
        return self._to_domain(row) if row is not None else None

    async def lock_slot(self, starts_at: datetime) -> None:
        await self._session.execute(text("SELECT pg_advisory_xact_lock(480015)"))

    async def add(self, reservation: Reservation) -> None:
        self._session.add(
            ReservationORM(
                id=reservation.id,
                reservation_code=reservation.reservation_code,
                customer_id=reservation.customer_id,
                customer_alias=reservation.customer_alias,
                party_size=reservation.party_size,
                starts_at=reservation.starts_at,
                status=reservation.status.value,
                created_at=reservation.created_at,
            )
        )

    async def cancel(self, reservation_id: UUID) -> None:
        await self._session.execute(
            update(ReservationORM)
            .where(
                ReservationORM.id == reservation_id,
                ReservationORM.status == ReservationStatus.CONFIRMED.value,
            )
            .values(status=ReservationStatus.CANCELLED.value)
        )


class SqlAlchemyPendingActionRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: PendingActionORM) -> PendingAction:
        return PendingAction(
            id=row.id,
            session_id=row.session_id,
            customer_id=row.customer_id,
            action_type=PendingActionType(row.action_type),
            payload=dict(row.payload),
            status=PendingActionStatus(row.status),
            expires_at=row.expires_at,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            executed_at=row.executed_at,
            result=dict(row.result) if row.result is not None else None,
        )

    async def get_owned(
        self, action_id: UUID, customer_id: UUID, session_id: UUID
    ) -> PendingAction | None:
        row = await self._session.scalar(
            select(PendingActionORM)
            .where(
                PendingActionORM.id == action_id,
                PendingActionORM.customer_id == customer_id,
                PendingActionORM.session_id == session_id,
            )
            .with_for_update()
        )
        return self._to_domain(row) if row is not None else None

    async def get_by_idempotency_key(
        self, idempotency_key: str, customer_id: UUID
    ) -> PendingAction | None:
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": f"{customer_id}:{idempotency_key}"},
        )
        row = await self._session.scalar(
            select(PendingActionORM).where(
                PendingActionORM.idempotency_key == idempotency_key,
                PendingActionORM.customer_id == customer_id,
            )
        )
        return self._to_domain(row) if row is not None else None

    async def add(self, action: PendingAction) -> None:
        self._session.add(
            PendingActionORM(
                id=action.id,
                session_id=action.session_id,
                customer_id=action.customer_id,
                action_type=action.action_type.value,
                payload=action.payload,
                status=action.status.value,
                expires_at=action.expires_at,
                idempotency_key=action.idempotency_key,
                created_at=action.created_at,
                executed_at=action.executed_at,
                result=action.result,
            )
        )

    async def save(self, action: PendingAction) -> None:
        await self._session.execute(
            update(PendingActionORM)
            .where(
                PendingActionORM.id == action.id,
                PendingActionORM.customer_id == action.customer_id,
                PendingActionORM.session_id == action.session_id,
            )
            .values(
                status=action.status.value, executed_at=action.executed_at, result=action.result
            )
        )


class SqlAlchemyHandoffTicketRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: HandoffTicketORM) -> HandoffTicket:
        return HandoffTicket(
            id=row.id,
            session_id=row.session_id,
            reason=row.reason,
            summary=row.summary,
            status=HandoffStatus(row.status),
            created_at=row.created_at,
        )

    async def get_owned(self, ticket_id: UUID, session_id: UUID) -> HandoffTicket | None:
        row = await self._session.scalar(
            select(HandoffTicketORM).where(
                HandoffTicketORM.id == ticket_id,
                HandoffTicketORM.session_id == session_id,
            )
        )
        return self._to_domain(row) if row is not None else None

    async def add(self, ticket: HandoffTicket) -> None:
        self._session.add(
            HandoffTicketORM(
                id=ticket.id,
                session_id=ticket.session_id,
                reason=ticket.reason,
                summary=ticket.summary,
                status=ticket.status.value,
                created_at=ticket.created_at,
            )
        )


class SqlAlchemyAuditEventRepository(RepositoryBase):
    @staticmethod
    def _to_domain(row: AuditEventORM) -> AuditEvent:
        return AuditEvent(
            id=row.id,
            request_id=row.request_id,
            session_id=row.session_id,
            event_type=row.event_type,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            outcome=row.outcome,
            created_at=row.created_at,
            metadata=dict(row.metadata_json),
        )

    async def append(
        self,
        request_id: UUID,
        session_id: UUID | None,
        event_type: str,
        entity_type: str,
        entity_id: UUID | None,
        outcome: str,
        metadata: dict[str, object],
        actor_staff_id: UUID | None = None,
    ) -> None:
        self._session.add(
            AuditEventORM(
                request_id=request_id,
                session_id=session_id,
                actor_staff_id=actor_staff_id,
                event_type=event_type,
                entity_type=entity_type,
                entity_id=entity_id,
                outcome=outcome,
                metadata_json=dict(metadata),
            )
        )

    async def list_for_session(self, session_id: UUID, limit: int = 100) -> list[AuditEvent]:
        rows = await self._session.scalars(
            select(AuditEventORM)
            .where(AuditEventORM.session_id == session_id)
            .order_by(AuditEventORM.created_at.desc())
            .limit(max(1, min(limit, 500)))
        )
        return [self._to_domain(row) for row in rows]


class SqlAlchemyStaffRepository(RepositoryBase):
    @staticmethod
    def _user(row: StaffUserORM | None) -> StaffUser | None:
        if row is None:
            return None
        return StaffUser(
            row.id,
            row.username,
            row.display_name,
            row.password_hash,
            StaffRole(row.role),
            row.is_active,
        )

    @staticmethod
    def _staff_session(row: StaffSessionORM | None) -> StaffSession | None:
        if row is None:
            return None
        return StaffSession(
            row.token_hash, row.csrf_hash, row.staff_id, row.expires_at, row.revoked_at
        )

    async def get_user_by_username(self, username: str) -> StaffUser | None:
        row = await self._session.scalar(
            select(StaffUserORM).where(StaffUserORM.username == username)
        )
        return self._user(row)

    async def get_user(self, staff_id: UUID) -> StaffUser | None:
        return self._user(await self._session.get(StaffUserORM, staff_id))

    async def add_session(self, session: StaffSession) -> None:
        self._session.add(
            StaffSessionORM(
                token_hash=session.token_hash,
                csrf_hash=session.csrf_hash,
                staff_id=session.staff_id,
                expires_at=session.expires_at,
                revoked_at=session.revoked_at,
            )
        )

    async def get_session(self, token_hash: str) -> StaffSession | None:
        return self._staff_session(await self._session.get(StaffSessionORM, token_hash))

    async def revoke_session(self, token_hash: str, revoked_at: datetime) -> bool:
        result = await self._session.execute(
            update(StaffSessionORM)
            .where(StaffSessionORM.token_hash == token_hash, StaffSessionORM.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        return bool(result.rowcount)

    @staticmethod
    def _handoff(row: HandoffTicketORM) -> StaffHandoffView:
        return StaffHandoffView(
            row.id, row.status, row.reason, row.summary, row.created_at, row.assigned_staff_id
        )

    async def list_handoffs(self, status: str | None, limit: int) -> list[StaffHandoffView]:
        statement = select(HandoffTicketORM)
        if status is not None:
            statement = statement.where(HandoffTicketORM.status == status)
        rows = await self._session.scalars(
            statement.order_by(HandoffTicketORM.created_at.desc()).limit(limit)
        )
        return [self._handoff(row) for row in rows]

    async def get_handoff(
        self, ticket_id: UUID, for_update: bool = False
    ) -> StaffHandoffView | None:
        statement = select(HandoffTicketORM).where(HandoffTicketORM.id == ticket_id)
        if for_update:
            statement = statement.with_for_update()
        row = await self._session.scalar(statement)
        return self._handoff(row) if row is not None else None

    async def save_handoff(
        self, ticket_id: UUID, status: str, assigned_staff_id: UUID | None
    ) -> None:
        await self._session.execute(
            update(HandoffTicketORM)
            .where(HandoffTicketORM.id == ticket_id)
            .values(
                status=status,
                assigned_staff_id=assigned_staff_id,
                resolved_at=datetime.now(UTC) if status == HandoffStatus.RESOLVED.value else None,
            )
        )

    async def list_reservations(self, query: str | None, limit: int) -> list[StaffReservationView]:
        statement = select(ReservationORM)
        if query and query.strip():
            statement = statement.where(
                func.upper(ReservationORM.reservation_code).like(f"{query.strip().upper()}%")
            )
        rows = await self._session.scalars(
            statement.order_by(ReservationORM.starts_at.desc()).limit(limit)
        )
        return [
            StaffReservationView(
                row.id, row.reservation_code, row.party_size, row.starts_at, row.status
            )
            for row in rows
        ]

    async def get_reservation(self, reservation_id: UUID) -> StaffReservationView | None:
        row = await self._session.get(ReservationORM, reservation_id)
        if row is None:
            return None
        return StaffReservationView(
            row.id, row.reservation_code, row.party_size, row.starts_at, row.status
        )

    async def overview(self) -> dict[str, int]:
        async def count(model, state: str) -> int:
            value = await self._session.scalar(
                select(func.count()).select_from(model).where(model.status == state)
            )
            return int(value or 0)

        return {
            "handoffs_open": await count(HandoffTicketORM, "open"),
            "handoffs_in_progress": await count(HandoffTicketORM, "in_progress"),
            "handoffs_resolved": await count(HandoffTicketORM, "resolved"),
            "reservations_confirmed": await count(ReservationORM, "confirmed"),
            "reservations_cancelled": await count(ReservationORM, "cancelled"),
        }

    async def list_activity(self, limit: int) -> list[AuditEvent]:
        rows = await self._session.scalars(
            select(AuditEventORM).order_by(AuditEventORM.created_at.desc()).limit(limit)
        )
        return [SqlAlchemyAuditEventRepository._to_domain(row) for row in rows]
