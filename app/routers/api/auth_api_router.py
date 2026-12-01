
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Cookie, Response, Request
from models.user_models import UserLogin
from services import auth_service
from config import settings

from routers.router_helpers import authenticate
from routers.api.api_helpers import register_api_exception_handlers, require_guest
auth_api_router = APIRouter(prefix="/api/sessions", tags=["Authentication"])

# Register shared API exception handlers once — applies to all endpoints
# on this router. Web routers are not affected.
register_api_exception_handlers(auth_api_router)


UNATHORIZED_HTTP_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired session"
)




# -- Login --
@auth_api_router.post("", status_code=status.HTTP_201_CREATED)
def login(
    login_data: UserLogin,
    response: Response,
    user_data: dict | None = Depends(require_guest)
):
    
    result = auth_service.login(
        login_data.username,
        login_data.password
    )
    
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    
    access_token, refresh_token = result
    
    response.set_cookie(
        key="access_token",
        value = access_token,
        httponly=True,
        samesite="lax",
        max_age=settings.access_token_expire_minutes
    )
    
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        max_age=settings.refresh_token_expire_secconds
    )
    
    
    
# -- Logout --
@auth_api_router.delete("/current", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    user_data: dict | None = Depends(authenticate)
):
    """Deletes th"""
  
  
    #-- if user found
    if user_data is not None:
        auth_service.revoke_refresh_token(user_data.get("user_id"))
        
        
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return response


