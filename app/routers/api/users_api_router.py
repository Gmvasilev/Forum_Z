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


from models.user_models import UserIn, UserPublicOut, UserFullOut
from routers.router_helpers import authenticate, is_admin
from routers.api.api_helpers import require_auth, require_admin, require_guest
from services import users_service, auth_service


users_api_router = APIRouter(prefix="/api/users", tags=["Users"])


UNATHORIZED_HTTP_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired session"
)


# ---------------- PUBLIC ------------------

# --- Create User ---
@users_api_router.post("", response_model= UserPublicOut)
def register_user(new_user: UserIn, user_data = Depends(require_guest)):

    new_user.password = auth_service.hash_password(
        new_user.password.get_secret_value()
    )
    return users_service.create(new_user)



# --- Top 10 users ---
@users_api_router.get("/top", response_model=list[UserPublicOut])
def top10():
    return users_service.get_top10_users()



# ------------------ USER ------------------

@users_api_router.get("/me", response_model=UserFullOut)
def personal_profile_info(user_data = Depends(require_auth)):
    
    return users_service.get_full_user_info(user_data)
    
    
    
#TODO full activity   /me/activiry get
#TODO update profile /me patch
#TODO deactivate profile /me delete


# ----------------- ADMIN -----------------
# --- Search by username, email, or first name 
@users_api_router.get("", response_model=list[UserPublicOut])
def all_users(user_data = Depends(authenticate)):
    """
    Not Authenticated: see top 10 users + like/dislike ratio
    Authorized: see all users sorted()
    Admin: able to search (username, email, first name or last name.)
    """
    
    if user_data is None:
        pass
        #see top 10 users + like/dislike ratio
    elif is_admin(user_data):
        pass
    else:
        pass
    
    # unathorized users can see top 10 users 
    # check_for authorization (admin) -> Unathorized 
    # check for authentication , add query params(username, email, first name (default None))
    pass



#TODO block user
#TODO unblock user 
#TODO promote user
#TODO demote user


# ------------------ MultiLevel ( different behavior based on authorization) ---------------

#TODO /users/{username} get


# --- Read current user
@users_api_router.get("/me", response_model= UserPublicOut)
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


