from fastapi import Request, Response, FastAPI
from services import auth_service
from exceptions import handled_errors
from config import settings

from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from exceptions.app_errors import AppError, AuthenticationError, WebRedirect


def authenticate(request: Request, response: Response) -> dict | None:
    """Register exception handlers that return API or Web responses based on the request path."""
    
    
    # -- Look for access_token --
    access_token = request.cookies.get("access_token")
    if access_token is None:
        return None
    
    try:
        user_data = auth_service.decode_access_token(access_token)
        
    except handled_errors.AccessTokenExpiredError:
        
        # -- Look for refresh_token --
        refresh_token = request.cookies.get("refresh_token")
        if refresh_token is None:
            return None
        
        # -- Extract payload from expired token
        # -- Catch corrupted signature
        # (jwt checks signature after expiration time)
        try:
            user_data = auth_service.extract_payload_from_expired_token(access_token)
        except handled_errors.AccessTokenInvalidError:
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
        
    except handled_errors.AccessTokenInvalidError:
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
 
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        """NotFoundError -> 404, ForbiddenError -> 403, other AppError -> its status_code.
        /api keeps JSON; web pages get a redirect (401 -> /login) or a page."""
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.message},
            )

        if isinstance(exc, WebRedirect):
            return RedirectResponse(exc.location, status_code=exc.status_code)

        if isinstance(exc, AuthenticationError):
            return RedirectResponse("/login", status_code=303)

        # TODO: render the error page template (404 / 403 / 503)
        return PlainTextResponse(exc.message, status_code=exc.status_code)
