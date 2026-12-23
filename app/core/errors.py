"""Safe, transport-independent application errors."""


class ApplicationError(Exception):
    """Base for expected application failures safe to map at a boundary."""

    code = "application_error"
    status_code = 400
    public_message = "The request could not be completed."


class DependencyUnavailable(ApplicationError):
    code = "dependency_unavailable"
    status_code = 503
    public_message = "A required service is temporarily unavailable."
