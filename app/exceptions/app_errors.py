from fastapi import status

class AppError(Exception):
    """500 Base class for application errors intended for global exception handling."""
    status_code = 500

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message



class UniqueConstraintError(AppError):
    """409_CONFLICT. Raised when a unique constraint is violated (e.g. duplicate username or email)."""
    status_code = status.HTTP_409_CONFLICT


class DatabaseUnavailableError(AppError):
    """503_SERVICE_UNAVAILABLE. Raised when the database server is unreachable or down."""
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    

class DatabaseValidationError(AppError):
    """400_BAD_REUQEST. Raised for other database constraint or validation failures."""
    status_code = status.HTTP_400_BAD_REQUEST


class InvalidInputError(AppError):
    """400_BAD_REQUEST. Raised when input fails business-rule validation before hitting the database."""
    status_code = status.HTTP_400_BAD_REQUEST
    
class RefferenceNotFoundError(AppError):
    """404_NOT_FOUND. Raised when refferences used for search, dont match anything."""
    status_code = status.HTTP_404_NOT_FOUND
    
class AuthorizationError(AppError):
    """403_FORBIDDEN. Raised when client wants to do something he is not allowed."""
    status_code = status.HTTP_403_FORBIDDEN
    
class AuthenticationError(AppError):
    """401_UNAUTHORIZED. Raised when client is not authenticated."""
    status_code = status.HTTP_401_UNAUTHORIZED
    
class ResourceLockedError(AppError):
    """423_LOCKED. Raised when attempting to access a locked resource."""
    status_code = status.HTTP_423_LOCKED

class WebRedirect(AppError):
    """303_SEE_OTHER. Web pages only: the global handler answers with a redirect to `location`
    (e.g. a logged-in user opening /login is sent to /)."""
    status_code = status.HTTP_303_SEE_OTHER

    def __init__(self, location: str):
        super().__init__(f"Redirect to {location}")
        self.location = location
