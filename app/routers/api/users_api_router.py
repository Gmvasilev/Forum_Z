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


from exceptions.database_errors import DatabaseValidationError
from models.user_models import UserIn, UserPublicOut, UserFullOut, UserUpdate
from routers.router_helpers import authenticate, is_admin
from routers.api.api_helpers import require_auth, require_admin, require_guest
from services import users_service, auth_service


users_api_router = APIRouter(prefix="/api/users", tags=["Users"])


# UNATHORIZED_HTTP_EXCEPTION = HTTPException(
#     status_code=status.HTTP_401_UNAUTHORIZED,
#     detail="Invalid or expired session"
# )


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
#TODO: get_personal_activity   /me/activiry get topics + replies (COULD)
#TODO: get_user_activity  /{username}/activity get ropics + replies (COULD)
#TODO: upload profile pic (COULD)
@users_api_router.get("/me", response_model=UserFullOut)
def personal_profile_info(user_data = Depends(require_auth)):
    
    return users_service.get_user_fullinfo(user_data)
    
    
@users_api_router.patch("/me", response_model = UserFullOut)
def update_personal_profile(update_data: UserUpdate, user_data:dict = Depends(require_auth)):
    
    username = user_data.get("username")
    
    auth_service.try_login(
        username,
        update_data.current_password.get_secret_value()
    )
    
    
    if update_data.new_password is not None:
        update_data.new_password = auth_service.hash_password(
            update_data.new_password.get_secret_value()
        )
    
    return users_service.update_user(username, update_data)
    
    

@users_api_router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_personal_profile(user_data:dict = Depends(require_auth)):
    
    username = user_data.get("username")
    
    users_service.deactivate_user(username)


# ----------------- ADMIN -----------------

#TODO: all_users /"" qery params ( username, email, firstn, lastn)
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





    
    
    
    
# ---------------------------------------------------------------------------
# -- ADMIN operations
# ---------------------------------------------------------------------------

# -- Delete User --
@users_api_router.delete("/{user_id}")
def admin_only_delete_user():
    
    # check for admin rights
    # soft delete user
    pass


