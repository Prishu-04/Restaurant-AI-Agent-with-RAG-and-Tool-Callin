"""Domain-level errors independent of HTTP and persistence frameworks."""


class DomainError(Exception):
    """Base class for deterministic business-rule failures."""


class InvalidBusinessData(DomainError):
    """Input violates a business invariant."""


class ResourceNotFound(DomainError):
    """Resource is absent or not owned by the requesting demo customer."""
