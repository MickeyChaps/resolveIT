import re
from typing import override

from sqlalchemy import exc


class ResolveITError(Exception):
    """Base class for all API errors in the ResolveIT application"""
    
    def __init__(self, message: str = "Service is temporarily unavailable. Please try again later."):
        self.name = self.__class__.__name__
        self.message = message
        super().__init__(self.name, self.message)

    @override
    def __str__(self):
        return f"{self.name}: {self.message}"

    @override
    def __repr__(self):
        return f"{self.name}: {self.message}"


class ExternalServiceError(ResolveITError):
    """Exception in external services, APIs, orthird-party services""" 

    def __init__(
        self,
        message: str = """
        We're experiencing technical difficulties right now. Please try again in a few minutes. If the problem persists, contact support.
        """, 
    ):
        super().__init__(message)

class DatabaseConnectionError(ExternalServiceError):
    """Exception for database connection errors"""

    def __init__(
        self,
        message: str = """
        We're experiencing technical difficulties right now. Please try again in a few minutes. If the problem persists, contact support.
        """, 
    ):
        super().__init__(message)

class InvalidTokenError(ResolveITError):
    """Exception for invalid or expired tokens"""

    def __init__(
        self,
        message: str = "The provided token is invalid or has expired. Please log in again.",
    ):
        super().__init__(message)

class IntegrityError(ResolveITError):
    """Exception for integrity errors, such as unique constraint violations"""

def format_db_integrity_error(e: exc.IntegrityError):
    """
    Handle database integrity errors.
    """

    error_msg = str(e.orig)
    if "UNIQUE constraint failed" in error_msg:
        match = re.search(r"UNIQUE constraint failed: \w+\.(\w+)", error_msg)
        if match:
            column_name = match.group(1)
            return f"Duplicate value for field: {column_name}"

    elif "NOT NULL constraint failed" in error_msg:
        match = re.search(r"NOT NULL constraint failed: \w+\.(\w+)", error_msg)
        if match:
            column_name = match.group(1)
            return f"Required field missing: {column_name}"

    elif "FOREIGN KEY constraint failed" in error_msg:
        return "Invalid reference to related record"

    return f"Database constraint violation: {error_msg}"

class EntityDoesNotExistError(ResolveITError):
    """Exception for entity not found errors"""

class DataError(ResolveITError):
    """Exception for data-related errors, such as invalid input or missing fields"""

class TicketNotFoundError(Exception):
  """Raised when a ticket does not exist."""

class UnAuthorizedError(Exception):
  """Raised when a user is not authorized to perform an action."""

class InvalidOperationError(Exception):
  """Raised when an operation is invalid for the current state or context."""

class UserAlreadyExistsError(Exception):
  """Raised when a user with the given email already exists."""

class UserNotFoundError(Exception):
  """Raised when a user record does not exist."""


class InvalidCredentialsError(Exception):
  """Raised when email or password is invalid."""


class InactiveUserError(Exception):
  """Raised when an inactive or disabled account attempts action."""

