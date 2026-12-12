from models.user_models import UserIn, UserRatingOut, UserFullOut, UserUpdate
from repositories import users_repository
from exceptions.app_errors import RefferenceNotFoundError, AuthorizationError, RefferenceNotFoundError, UniqueConstraintError
import math, heapq



def cnt_active_users() -> int:
    return users_repository.count_active_users()



def create(user: UserIn) -> UserRatingOut:
    
    
    if users_repository.is_user_data_taken(user.username, user.email):
        raise UniqueConstraintError("Username or email already taken.")
    
    user_id = users_repository.insert(user.model_dump())
    
    return UserRatingOut(
        user_id=user_id,
        username= user.username,
        rating=0
        )
    

#= test cases: (no users in the db) , ()
def get_top10_users() -> list[UserRatingOut]:
    
    users_data = users_repository.get_user_leaderboard_data()
    
    # Lazy evaluation avoids building an intermediate list of rated users
    rated_users = (
        (user[0], user[1], _calculate_rating(user[2], user[3]))
        for user in users_data
    )
    
    
    # Select the 10 highest-rated users using a min-heap
    top_10 = heapq.nlargest(
        10,
        rated_users,
        key=lambda user: user[2]
    )
    
    return [
        UserRatingOut.from_query_result(
            *row
        )
        for row in top_10
    ]
    

#= test cases: (user not existing), (user_existing)
def get_user_fullinfo(user_data: dict):
    
    username = user_data.get("username")
    row = users_repository.get_user_full_by_username(username)
    
    if not row:
        raise RefferenceNotFoundError(f"User {username} not found.")
    
    return UserFullOut.from_query_result(*row)


#= test cases: (user not found , wrong_password, blank update fields)
def update_user(username: str, update_data: UserUpdate):
    
    users_repository.update_user_by_username(username, update_data.get_update_fields())
    
    return UserFullOut.from_query_result(
        *users_repository.get_user_full_by_username(username)
    )
    
    
#= test cases: (user not found)
def deactivate_user(username: str):
    
    if not users_repository.deactivate_user(username):
        raise RefferenceNotFoundError(f"Couldn't delete user {username}.")
    
    
#= test cases (user not found, setting the correct status, not chaning the status when its the same)
def set_user_blocked_status(username: str, is_blocked: bool):
    if not users_repository.set_user_is_blocked(username, is_blocked):
        raise RefferenceNotFoundError(f"User \"{username}\" not found. Blocking user failed.")


#= test cases (user not found , setting the correct role, not chaning the role when its the same)
def set_user_role(username: str, role: str):
    if not users_repository.set_user_role(username, role):
        raise RefferenceNotFoundError(f"User \"{username}\" not found. Setting user role failed")
  
    
def _calculate_rating(likes: int, dislikes: int) -> float:
    total = likes + dislikes

    #- Prevent zero division
    if total == 0:
        return 0.0

    return round((likes / total) * math.sqrt(total), 2)
    
def get_all_users(search_data: dict):
    result = users_repository.search_users(search_data)

    return [
        UserFullOut.from_query_result(
            *row
        )
        for row in result
    ]
def load_user(user: dict | None) -> dict | None:
    """
    Get the user's current user_id, admin role and blocked status from the database.
    """

    status = users_repository.get_status(user.get('user_id'))
    if status is None:
        raise RefferenceNotFoundError("User not found")

    role, is_blocked = status

    return {
        "user_id": user.get('user_id'),
        "username": user.get('username'),
        "role": role,
        "is_blocked": bool(is_blocked)
    }

