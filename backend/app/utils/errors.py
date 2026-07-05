"""
Custom exception classes for the application.

Defines domain-specific exceptions for better error handling and API error responses.
"""


class CodeityException(Exception):
    """
    Base exception for all application-specific errors.
    
    All custom exceptions should inherit from this class.
    """

    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500):
        """
        Initialize a Codity exception.
        
        Args:
            message: Human-readable error message.
            code: Machine-readable error code.
            status_code: HTTP status code to return.
        """
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)


class NotFoundError(CodeityException):
    """Raised when a resource is not found."""

    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, code="NOT_FOUND", status_code=404)


class ValidationError(CodeityException):
    """Raised when input validation fails."""

    def __init__(self, message: str = "Validation failed"):
        super().__init__(message, code="VALIDATION_ERROR", status_code=400)


class UnauthorizedError(CodeityException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, code="UNAUTHORIZED", status_code=401)


class ForbiddenError(CodeityException):
    """Raised when user lacks permission for an operation."""

    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, code="FORBIDDEN", status_code=403)


class ConflictError(CodeityException):
    """Raised when there's a conflict (e.g., duplicate entry)."""

    def __init__(self, message: str = "Conflict"):
        super().__init__(message, code="CONFLICT", status_code=409)


class JobClaimError(CodeityException):
    """Raised when a job cannot be claimed."""

    def __init__(self, message: str = "Failed to claim job"):
        super().__init__(message, code="JOB_CLAIM_ERROR", status_code=409)


class WorkerError(CodeityException):
    """Raised for worker-related errors."""

    def __init__(self, message: str = "Worker error"):
        super().__init__(message, code="WORKER_ERROR", status_code=500)


class SchedulerError(CodeityException):
    """Raised for scheduler-related errors."""

    def __init__(self, message: str = "Scheduler error"):
        super().__init__(message, code="SCHEDULER_ERROR", status_code=500)
