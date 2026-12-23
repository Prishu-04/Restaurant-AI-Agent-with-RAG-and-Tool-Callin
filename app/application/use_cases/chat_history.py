"""Session-owned chat history read and append operations."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.application.chat import ChatMessage
from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.exceptions import ResourceNotFound


class ChatHistory:
    def __init__(self, factory: UnitOfWorkFactory) -> None:
        self._factory = factory

    async def list(self, session_id: UUID, limit: int = 100) -> tuple[ChatMessage, ...]:
        async with self._factory() as uow:
            if await uow.sessions.get_customer_id(session_id) is None:
                raise ResourceNotFound("Demo session was not found.")
            return tuple(await uow.chat_messages.list_for_session(session_id, limit))

    async def append_turn(
        self,
        session_id: UUID,
        user_content: str,
        assistant_content: str,
        assistant_metadata: dict[str, object],
    ) -> None:
        async with self._factory() as uow:
            if await uow.sessions.get_customer_id(session_id) is None:
                raise ResourceNotFound("Demo session was not found.")
            now = datetime.now(UTC)
            await uow.chat_messages.add(
                ChatMessage(uuid4(), session_id, "user", user_content, now, {})
            )
            await uow.chat_messages.add(
                ChatMessage(
                    uuid4(),
                    session_id,
                    "assistant",
                    assistant_content,
                    now + timedelta(microseconds=1),
                    assistant_metadata,
                )
            )
            await uow.commit()
