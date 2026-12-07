"""API router for users — register, login, and get current user."""

from fastapi import (
    APIRouter,
    Query,
    status,
    Cookie,
    Request,
    Depends,
    HTTPException
)
from typing import Annotated


from exceptions.database_errors import DatabaseValidationError
import models.user_models as u_m
from routers.router_helpers import authenticate, is_admin
from routers.api.api_helpers import require_auth, require_admin, require_guest
from services import users_service, auth_service


users_api_router = APIRouter(prefix="/api/users", tags=["Users"])


# UNATHORIZED_HTTP_EXCEPTION = HTTPException(
#     status_code=status.HTTP_401_UNAUTHORIZED,
#     detail="Invalid or expired session"
# )

# ----------------------------------------------------------------
# -- PUBLIC 
# ----------------------------------------------------------------


# --- Create User ---
@users_api_router.post("", response_model= u_m.UserRatingOut)
def register_user(new_user: u_m.UserIn, user_data = Depends(require_guest)):

    new_user.password = auth_service.hash_password(
        new_user.password.get_secret_value()
    )
    return users_service.create(new_user)


# --- Top 10 users ---
@users_api_router.get("/top", response_model=list[u_m.UserRatingOut])
def top10():
    return users_service.get_top10_users()





# ----------------------------------------------------------------
# -- USER 
# ----------------------------------------------------------------

#TODO: get_personal_activity   /me/activiry get topics + replies (COULD)
#TODO: get_user_activity  /{username}/activity get ropics + replies (COULD)
#TODO: upload profile pic (COULD)


@users_api_router.get("/me", response_model=u_m.UserFullOut)
def personal_profile_info(user_data = Depends(require_auth)):
    
    return users_service.get_user_fullinfo(user_data)
    
    
@users_api_router.patch("/me", response_model = u_m.UserFullOut)
def update_personal_profile(update_data: u_m.UserUpdate, user_data:dict = Depends(require_auth)):
    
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



# ----------------------------------------------------------------
# -- ADMIN
# ----------------------------------------------------------------


# --- Search by username, email, or first name 
@users_api_router.get("", response_model=list[u_m.UserFullOut])
def all_users(
    search: Annotated[u_m.UserSearchQuery, Query()],       
    user_data = Depends(require_admin)
):
    return users_service.get_all_users(search.get_search_fields())


@users_api_router.put("/{username}/access", status_code=status.HTTP_200_OK)
def set_user_blocked_status(username: str, status: u_m.UserBlockedStatus ,user_data=Depends(require_admin)):
    users_service.set_user_blocked_status(username, status.is_blocked)
    

@users_api_router.put("/{username}/role", status_code=status.HTTP_200_OK)
def change_user_role(username: str, new_role: u_m.UserRoleUpdate, user_data=Depends(require_admin)):
    users_service.set_user_role(username , new_role.role)



# ----------------------------------------------------------------
# -- MULTILEVEL ( different behavior based on authorization)
# ----------------------------------------------------------------

#TODO /users/{username} get

