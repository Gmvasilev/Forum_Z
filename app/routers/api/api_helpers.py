
from routers.router_helpers import authenticate

from fastapi import Request, status, APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from exceptions.database_errors import (
    DatabaseError,
    DatabaseUnavailableError,
    UniqueConstraintError,
    DatabaseValidationError,
    InvalidInputError,
)

def require_auth(user_data: dict | None = Depends(authenticate)):
    """ Raises HTTP_401_UNATHORIZED if user is not authenticated.\n
    Or returns the result from authenticate"""
    
    if user_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required."
        )
        
    return user_data
    
    
def require_admin(user_data: dict | None = Depends(require_auth)):
    """ Raises HTTP_403_FORBIDEN if user is not admin.\n
    Or returns the result from authenticate"""
    
    if user_data.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required."
        )
    
    return user_data
    
def require_guest(
    user_data: dict | None = Depends(authenticate)):
    """ Raises HTTP_409_CONFLICT if user is authenticated.\n
    Or returns the result from authenticate"""

    if user_data is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Already authenticated"
        )
        
    return user_data
    
    

def register_api_exception_handlers(router: APIRouter):
    """Register shared JSON error handlers on an API router. Call once per API router (users, auth, topics, etc.); 
    web routers are unaffected.

    'request' is in every handler signature because Starlette calls handlers as `handler(request, exc)`
    """

    @router.exception_handler(UniqueConstraintError)
    async def unique_constraint_handler(request: Request, exc: UniqueConstraintError):
        """Duplicate username or email (and etc..) (MariaDB errno 1062) -> 409 Conflict."""
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @router.exception_handler(DatabaseUnavailableError)
    async def database_unavailable_handler(request: Request, exc: DatabaseUnavailableError):
        """Database server unreachable (errno 2002/2003/2006/2013) -> 503 Service Unavailable."""
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )

    @router.exception_handler(DatabaseValidationError)
    async def db_validation_handler(request: Request, exc: DatabaseValidationError):
        """Other DB constraint failures (check constraints, FK violations) -> 400 Bad Request."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @router.exception_handler(DatabaseError)
    async def database_error_handler(request: Request, exc: DatabaseError):
        """Unexpected database error -> 500 Internal Server Error."""
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": str(exc)},
        )

    @router.exception_handler(InvalidInputError)
    async def invalid_input_handler(request: Request, exc: InvalidInputError):
        """Business-rule validation failure before hitting the database -> 400 Bad Request."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )