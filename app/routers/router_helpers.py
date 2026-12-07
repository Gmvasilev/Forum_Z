# from typing import Annotated                                        # TODO : remove soon
# from fastapi import Depends, Cookie, Request, Response              # TODO : remove soon


# from fastapi.security import OAuth2PasswordBearer                   # TODO : remove soon
# from jwt.exceptions import InvalidTokenError,ExpiredSignatureError  # TODO : remove soon

from fastapi import Request, Response, FastAPI, status
from services import auth_service
from exceptions import auth_errors
from config import settings

from fastapi.responses import JSONResponse

from exceptions.database_errors import (
    DatabaseError,
    DatabaseUnavailableError,
    UniqueConstraintError,
    DatabaseValidationError,
    InvalidInputError,
    RefferenceNotFoundError,
    NoAuthorizationAccessError
)

from exceptions.app_errors import AppError

def authenticate(request: Request, response: Response) -> dict | None:
    """Register exception handlers that return API or Web responses based on the request path."""
    
    
    # -- Look for access_token --
    access_token = request.cookies.get("access_token")
    if access_token is None:
        return None
    
    try:
        user_data = auth_service.decode_access_token(access_token)
        
    except auth_errors.AccessTokenExpiredError:
        
        # -- Look for refresh_token --
        refresh_token = request.cookies.get("refresh_token")
        if refresh_token is None:
            return None
        
        # -- Extract payload from expired token
        # -- Catch corrupted signature
        # (jwt checks signature after expiration time)
        try:
            user_data = auth_service.extract_payload_from_expired_token(access_token)
        except auth_errors.AccessTokenInvalidError:
            return None                             
        
        # data for the same user freshly fetched from the db
        user_data_db  = auth_service.validate_refresh_token(user_data["user_id"], refresh_token)

        if user_data_db is None:
            return None
        
        new_access_token = auth_service.create_access_token(user_data_db)
        
        # -- Attach new access_token 
        response.set_cookie(
            key="access_token",
            value = new_access_token,
            httponly=True,
            samesite="lax",
            max_age=settings.access_token_expire_minutes * 60 * 2
        )
        
        return user_data_db
        
    except auth_errors.AccessTokenInvalidError:
        return None

    return user_data




def is_admin(user_data: dict):
    """Checks JWT's payload(role key)"""
    
    if user_data.get("role") == "admin":
        return True
    
    return False





def register_api_exception_handlers(app: FastAPI):
    """Register shared JSON error handlers on an API router. Call once per API router (users, auth, topics, etc.); 
    web routers are unaffected.

    'request' is in every handler signature because Starlette calls handlers as `handler(request, exc)`
    """


    @app.exception_handler(UniqueConstraintError)
    def unique_constraint_handler(request: Request, exc: UniqueConstraintError):
        """Duplicate username or email (and etc..) (MariaDB errno 1062) -> 409 Conflict."""
        
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={"detail": str(exc)},
            )
            
        #TODO: add web handler ( remove_raise)
        raise exc



    @app.exception_handler(DatabaseUnavailableError)
    def database_unavailable_handler(request: Request, exc: DatabaseUnavailableError):
        """Database server unreachable (errno 2002/2003/2006/2013) -> 503 Service Unavailable."""
        
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": str(exc)},
            )
            
        #TODO: add web handler ( remove_raise)
        raise exc


    @app.exception_handler(DatabaseValidationError)
    def db_validation_handler(request: Request, exc: DatabaseValidationError):
        """Other DB constraint failures (check constraints, FK violations) -> 400 Bad Request."""
        
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": str(exc)},
            )
        
        
        #TODO: add web handler ( remove_raise)
        raise exc

    @app.exception_handler(DatabaseError)
    def database_error_handler(request: Request, exc: DatabaseError):
        """Unexpected database error -> 500 Internal Server Error."""
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": str(exc)},
            )
        
    
        #TODO: add web handler ( remove_raise)
        raise exc

    @app.exception_handler(InvalidInputError)
    def invalid_input_handler(request: Request, exc: InvalidInputError):
        """Business-rule validation failure before hitting the database -> 400 Bad Request."""
        
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": str(exc)},
            )
        
        
        #TODO: add web handler ( remove_raise)
        raise exc
    
    
    @app.exception_handler(RefferenceNotFoundError)
    def refference_not_found(request: Request, exc: RefferenceNotFoundError):
        """Searching by refference that cannot be found -> 404 Not Found."""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        """NotFoundError -> 404, ForbiddenError -> 403, other AppError -> its status_code."""
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.message},
            )

        #TODO: add web handler
        raise exc
        
        if request.url.path.startswith("/api"):
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={"detail": str(exc)}
            )
        
        #TODO: add web handler ( remove_raise)
        raise exc
    
    @app.exception_handler(NoAuthorizationAccessError)
    def no_permission(request: Request, exc: NoAuthorizationAccessError):
        """Action without permission -> 403 Forbiden"""
        
        if request.url.path.startswith("/api"):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": str(exc)}
            )
            
        #TODO: add web handler  ( remove_raise)
        raise exc