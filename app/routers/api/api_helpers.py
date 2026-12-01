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
    """Register shared exception handlers on an API router.

    Call this on every API router (users, auth, topics, etc.) so all API
    endpoints return consistent JSON error responses. Web routers are left
    untouched so they can render HTML error pages or flash messages instead.
    """

    @router.exception_handler(UniqueConstraintError)
    async def unique_constraint_handler(request: Request, exc: UniqueConstraintError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @router.exception_handler(DatabaseUnavailableError)
    async def database_unavailable_handler(request: Request, exc: DatabaseUnavailableError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )

    @router.exception_handler(DatabaseValidationError)
    async def db_validation_handler(request: Request, exc: DatabaseValidationError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @router.exception_handler(DatabaseError)
    async def database_error_handler(request: Request, exc: DatabaseError):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": str(exc)},
        )

    @router.exception_handler(InvalidInputError)
    async def invalid_input_handler(request: Request, exc: InvalidInputError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )