"""API router for users — register, login, and get current user."""

from fastapi import (
    APIRouter,
    Query,
    Response,
    status,
    Depends
)
from typing import Annotated


import models.user_models as u_m
from models.topic import PublicTopic
from routers.api.api_helpers import require_auth, require_admin, require_guest
from services import users_service, auth_service, invitations_service, replies_service, topics_service
from exceptions import app_errors

from models.invitation import MyInvitation

from models.invitation import InvitationListQuery
from models.topic import Page

users_api_router = APIRouter(prefix="/api/users", tags=["Users"])

my_invitations_api_router = APIRouter(prefix="/api/users/me/invitations", tags= ['Invitations'])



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

#TODO: get_user_activity  /{username}/activity get ropics + replies (COULD)
#TODO: upload profile pic (COULD)

@users_api_router.get("/me/activity", response_model = u_m.UserActivity)
def get_personal_activity(user_data: dict | None = Depends(require_auth)):
    
    user_topics = topics_service.get_topics_by_author(user_data.get("user_id"))
    user_replies = replies_service.get_user_replies(user_data)
    
    return u_m.UserActivity.from_query_result(
        user_topics,
        user_replies
    )
    
    
@users_api_router.get("/me", response_model=u_m.UserFullOut)
def personal_profile_info(user_data = Depends(require_auth)):
    
    return users_service.get_user_fullinfo(user_data)
    
    
@users_api_router.patch("/me", response_model = u_m.UserFullOut)
def update_personal_profile(update_data: u_m.UserUpdate, user_data:dict = Depends(require_auth)):
    
    username = user_data.get("username")
    
    if not auth_service.try_login(
        username,
        update_data.current_password.get_secret_value()
    ):
        raise app_errors.AuthenticationError("Invalid username or password")
    
    if update_data.new_password is not None:
        update_data.new_password = auth_service.hash_password(
            update_data.new_password.get_secret_value()
        )
    
    return users_service.update_user(username, update_data)
    

@users_api_router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_personal_profile(response: Response, user_data:dict = Depends(require_auth)):
    
    username = user_data.get("username")
    
    users_service.deactivate_user(username)
    auth_service.revoke_refresh_token(user_data)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")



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
# -- My inbox (invitations)
# ----------------------------------------------------------------


@my_invitations_api_router.get("", response_model= Page[MyInvitation], summary= 'My pending invitations')
def get_my_invitations(query: Annotated[InvitationListQuery, Query()], user: dict = Depends(require_auth)):
    """Topics the user is invited to. Newest first."""
    return invitations_service.get_my_invitations(user, query)



# ----------------------------------------------------------------
# -- MULTILEVEL ( different behavior based on authorization)
# ----------------------------------------------------------------

#TODO /users/{username} get

