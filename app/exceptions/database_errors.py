class DatabaseError(Exception):
    """Base class for all database-related errors."""


class UniqueConstraintError(DatabaseError):
    """Raised when a unique constraint is violated (e.g. duplicate username or email)."""


class DatabaseUnavailableError(DatabaseError):
    """Raised when the database server is unreachable or down."""


class DatabaseValidationError(DatabaseError):
    """Raised for other database constraint or validation failures."""


class InvalidInputError(Exception):
    """Raised when input fails business-rule validation before hitting the database."""
    
class RefferenceNotFoundError(Exception):
    """Raised when refferences used for search, dont match anything."""
    
class NoAuthorizationAccessError(Exception):
    """Raised when client wants to do something he is not allowed."""