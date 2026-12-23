from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.adapters.outbound.security.pbkdf2_password_hasher import Pbkdf2PasswordHasher
from app.application.use_cases.staff_authentication import StaffAuthentication
from app.application.use_cases.staff_workspace import StaffWorkspace
from app.domain.entities.staff import StaffPrincipal, StaffRole, StaffUser
from app.domain.exceptions import PermissionDenied, ResourceNotFound
from app.domain.services.staff_permissions import StaffPermissions


class MemoryUow:
    def __init__(self, store):
        self.store = store
        self.staff = self
        self.audit_events = self
        self.events = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def commit(self):
        return None

    async def get_user_by_username(self, username):
        return self.store["users"].get(username)

    async def get_user(self, staff_id):
        return next((user for user in self.store["users"].values() if user.id == staff_id), None)

    async def add_session(self, session):
        self.store["sessions"][session.token_hash] = session

    async def get_session(self, token_hash):
        return self.store["sessions"].get(token_hash)

    async def revoke_session(self, token_hash, revoked_at):
        current = self.store["sessions"].get(token_hash)
        if current is None or current.revoked_at is not None:
            return False
        self.store["sessions"][token_hash] = replace(current, revoked_at=revoked_at)
        return True

    async def append(self, *args, **kwargs):
        self.events.append((args, kwargs))


class MemoryFactory:
    def __init__(self, store):
        self.store = store

    def __call__(self):
        return MemoryUow(self.store)


class EmptyWorkspaceUow(MemoryUow):
    async def get_handoff(self, ticket_id, for_update=False):
        return None

    async def get_reservation(self, reservation_id):
        return None


class EmptyWorkspaceFactory:
    def __call__(self):
        return EmptyWorkspaceUow({"users": {}, "sessions": {}})


@pytest.fixture
def staff_fixture():
    hasher = Pbkdf2PasswordHasher()
    user = StaffUser(
        uuid4(),
        "viewer.one",
        "Viewer One",
        hasher.hash("a-unique-test-password"),
        StaffRole.VIEWER,
        True,
    )
    store = {"users": {user.username: user}, "sessions": {}}
    return user, store, hasher, StaffAuthentication(MemoryFactory(store), hasher)


def test_password_hash_is_salted_and_verified():
    hasher = Pbkdf2PasswordHasher()
    first = hasher.hash("unique-staff-password")
    second = hasher.hash("unique-staff-password")
    assert first != second
    assert hasher.verify("unique-staff-password", first)
    assert not hasher.verify("wrong-password", first)
    assert not hasher.verify("wrong-password", "invalid-hash")


def test_staff_role_matrix_is_least_privilege():
    for operation in ("overview", "handoffs.read", "reservations.read", "activity.read"):
        assert StaffPermissions.allows(StaffRole.VIEWER, operation)
        assert StaffPermissions.allows(StaffRole.OPERATOR, operation)
    assert not StaffPermissions.allows(StaffRole.VIEWER, "handoffs.assign")
    assert not StaffPermissions.allows(StaffRole.VIEWER, "handoffs.resolve")
    assert StaffPermissions.allows(StaffRole.OPERATOR, "handoffs.assign")
    assert StaffPermissions.allows(StaffRole.OPERATOR, "handoffs.resolve")
    assert not StaffPermissions.allows(StaffRole.OPERATOR, "reservations.cancel")


async def test_staff_login_session_expiry_and_revocation(staff_fixture):
    user, store, _hasher, auth = staff_fixture
    login = await auth.login(user.username, "a-unique-test-password", uuid4())
    assert login is not None
    assert login.principal.role is StaffRole.VIEWER
    assert login.principal.session_expires_at > datetime.now(UTC)
    assert (
        await auth.authenticate(login.session_token, login.csrf_token, uuid4()) == login.principal
    )

    token_hash = next(iter(store["sessions"]))
    store["sessions"][token_hash] = replace(
        store["sessions"][token_hash], expires_at=datetime.now(UTC) - timedelta(seconds=1)
    )
    assert await auth.authenticate(login.session_token, login.csrf_token, uuid4()) is None

    login = await auth.login(user.username, "a-unique-test-password", uuid4())
    assert login is not None
    await auth.logout(login.session_token, uuid4())
    assert await auth.authenticate(login.session_token, login.csrf_token, uuid4()) is None


async def test_login_rejects_bad_password_and_inactive_user(staff_fixture):
    user, store, _hasher, auth = staff_fixture
    assert await auth.login(user.username, "wrong-password-long", uuid4()) is None
    store["users"][user.username] = replace(user, is_active=False)
    assert await auth.login(user.username, "a-unique-test-password", uuid4()) is None
    assert not store["sessions"]


async def test_viewer_cannot_assign_or_resolve_handoffs():
    workspace = StaffWorkspace(EmptyWorkspaceFactory())
    principal = StaffPrincipal(uuid4(), "viewer", "Viewer", StaffRole.VIEWER, datetime.now(UTC))
    with pytest.raises(PermissionDenied):
        await workspace.assign_handoff(principal, uuid4(), uuid4())
    with pytest.raises(PermissionDenied):
        await workspace.resolve_handoff(principal, uuid4(), uuid4())


async def test_missing_handoff_reference_is_not_accessible_to_operator():
    workspace = StaffWorkspace(EmptyWorkspaceFactory())
    principal = StaffPrincipal(
        uuid4(), "operator", "Operator", StaffRole.OPERATOR, datetime.now(UTC)
    )
    with pytest.raises(ResourceNotFound):
        await workspace.handoff(principal, uuid4())
    with pytest.raises(ResourceNotFound):
        await workspace.assign_handoff(principal, uuid4(), uuid4())


async def test_missing_reservation_reference_is_not_accessible_to_viewer():
    workspace = StaffWorkspace(EmptyWorkspaceFactory())
    principal = StaffPrincipal(
        uuid4(), "viewer", "Viewer", StaffRole.VIEWER, datetime.now(UTC)
    )
    with pytest.raises(ResourceNotFound):
        await workspace.reservation(principal, uuid4())
