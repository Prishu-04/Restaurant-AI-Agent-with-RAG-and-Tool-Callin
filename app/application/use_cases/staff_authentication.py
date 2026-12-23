"""Staff credential verification and revocable opaque session lifecycle."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.application.ports.staff import PasswordHasher
from app.application.ports.unit_of_work import UnitOfWorkFactory
from app.domain.entities.staff import StaffPrincipal, StaffSession


@dataclass(frozen=True, slots=True)
class StaffLogin:
    principal: StaffPrincipal
    session_token: str
    csrf_token: str


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class StaffAuthentication:
    SESSION_TTL = timedelta(hours=8)

    def __init__(self, factory: UnitOfWorkFactory, password_hasher: PasswordHasher) -> None:
        self._factory = factory
        self._password_hasher = password_hasher

    async def login(self, username: str, password: str, request_id: UUID) -> StaffLogin | None:
        normalized = username.strip().casefold()
        async with self._factory() as uow:
            user = await uow.staff.get_user_by_username(normalized)
            encoded = user.password_hash if user is not None else "invalid-hash"
            verified = self._password_hasher.verify(password, encoded)
            if user is None or not user.is_active or not verified:
                await uow.audit_events.append(
                    request_id,
                    None,
                    "staff.login",
                    "staff_user",
                    user.id if user else None,
                    "denied",
                    {"reason": "invalid_credentials"},
                    actor_staff_id=user.id if user else None,
                )
                await uow.commit()
                return None

            now = datetime.now(UTC)
            session_token, csrf_token = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            expires_at = now + self.SESSION_TTL
            await uow.staff.add_session(
                StaffSession(_digest(session_token), _digest(csrf_token), user.id, expires_at, None)
            )
            await uow.audit_events.append(
                request_id,
                None,
                "staff.login",
                "staff_user",
                user.id,
                "allowed",
                {"role": user.role.value},
                actor_staff_id=user.id,
            )
            await uow.commit()
            return StaffLogin(
                StaffPrincipal(user.id, user.username, user.display_name, user.role, expires_at),
                session_token,
                csrf_token,
            )

    async def authenticate(
        self, session_token: str, csrf_token: str, request_id: UUID
    ) -> StaffPrincipal | None:
        if not session_token or not csrf_token:
            return None
        async with self._factory() as uow:
            session = await uow.staff.get_session(_digest(session_token))
            now = datetime.now(UTC)
            if (
                session is None
                or session.revoked_at is not None
                or session.expires_at <= now
                or not hmac.compare_digest(session.csrf_hash, _digest(csrf_token))
            ):
                return None
            user = await uow.staff.get_user(session.staff_id)
            if user is None or not user.is_active:
                return None
            return StaffPrincipal(
                user.id, user.username, user.display_name, user.role, session.expires_at
            )

    async def logout(self, session_token: str, request_id: UUID) -> None:
        if not session_token:
            return
        async with self._factory() as uow:
            token_hash = _digest(session_token)
            session = await uow.staff.get_session(token_hash)
            if session is not None and session.revoked_at is None:
                now = datetime.now(UTC)
                await uow.staff.revoke_session(token_hash, now)
                await uow.audit_events.append(
                    request_id,
                    None,
                    "staff.logout",
                    "staff_user",
                    session.staff_id,
                    "allowed",
                    {},
                    actor_staff_id=session.staff_id,
                )
                await uow.commit()
