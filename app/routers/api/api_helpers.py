from fastapi import Request, Response, HTTPException, status, APIRouter
from fastapi.responses import JSONResponse
from routers.router_helpers import authenticate
from exceptions.database_errors import (
    DatabaseError,
    DatabaseUnavailableError,
    UniqueConstraintError,
    DatabaseValidationError,
    InvalidInputError,
)


def require_api_user(
    request: Request,
    response: Response
) -> dict:
    """Returns user_payload on success, raises HTTP 401 if not authenticated.

    Use this for API endpoints that require a logged-in user.
    API clients (JS/mobile) expect a JSON 401 response, not a redirect.
    """
    user_data = authenticate(request, response)
    if user_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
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