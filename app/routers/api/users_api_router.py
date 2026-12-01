"""API router for users — register, login, and get current user."""

from fastapi import (
    APIRouter,
    status,
    Cookie,
    Request,
    Depends,
    HTTPException
)

from typing import Annotated
from models.user_models import UserIn, UserOut
from routers.router_helpers import authenticate
from routers.api.api_helpers import register_api_exception_handlers
from services import users_service, auth_service


users_api_router = APIRouter(prefix="/api/users", tags=["Users"])

# Register shared API exception handlers once — applies to all endpoints
# on this router. Web routers are not affected.
register_api_exception_handlers(users_api_router)


UNATHORIZED_HTTP_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired session"
)




# --- Create User ---
@users_api_router.post("", response_model= UserOut)
def register_user(new_user: UserIn):

    new_user.password = auth_service.hash_password(
        new_user.password.get_secret_value()
    )
    return users_service.create(new_user)

# --- Search by username, email, or first name 
@users_api_router.get("", response_model=list[UserOut])
def all_users():
    """
    Not Authenticated: see top 10 users + like/dislike ratio
    Authorized: see all users sorted
    Admin: able to search
    """
    
    # unathorized users can see top 10 users 
    # check_for authorization (admin) -> Unathorized 
    # check for authentication , add query params(username, email, first name (default None))
    pass

# --- Read current user
@users_api_router.get("/me", response_model= UserOut)
def get_current_user_info():
    # check for authentication -> Unathorized
    pass
  
# -- Update User Data ---
@users_api_router.patch("/me")
def update_current_user_data():
    pass

# -- Change User Password --
@users_api_router.put("/me/password")
def change_current_user_password():
    # check for authentication -> Unathorized
    pass


@users_api_router.delete("/me")
def delete_current_user():
    # check for authentication -> Unathorized
    pass

    
    
    
    
# ---------------------------------------------------------------------------
# -- ADMIN operations
# ---------------------------------------------------------------------------

# -- Delete User --
@users_api_router.delete("/{user_id}")
def admin_only_delete_user():
    
    # check for admin rights
    # soft delete user
    pass


