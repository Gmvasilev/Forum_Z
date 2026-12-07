
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Cookie, Response, Request
from models.user_models import UserLogin
from services import auth_service
from config import settings

from routers.api.api_helpers import require_guest, require_auth
auth_api_router = APIRouter(prefix="/api/sessions", tags=["Authentication"])


# UNATHORIZED_HTTP_EXCEPTION = HTTPException(
#     status_code=status.HTTP_401_UNAUTHORIZED,
#     detail="Invalid or expired session"
# )




# -- Login --
@auth_api_router.post("", status_code=status.HTTP_201_CREATED)
def login(
    login_data: UserLogin,
    response: Response,
    user_data: dict | None = Depends(require_guest)
):
    
    result = auth_service.login(
        login_data.username,
        login_data.password.get_secret_value()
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
        max_age=settings.access_token_expire_minutes * 60 * 2
    )
    
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        max_age=settings.refresh_token_expire_seconds
    )
    
    
    
# -- Logout --
@auth_api_router.delete("/current", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    user_data: dict | None = Depends(require_auth)
):
  
    auth_service.revoke_refresh_token(user_data)
        
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return response


