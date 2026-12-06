from models.user_models import UserIn, UserPublicOut, UserFullOut, UserUpdate
from repositories import users_repository
from exceptions.database_errors import RefferenceNotFoundError
import math, heapq



def cnt_active_users() -> int:
    return users_repository.count_active_users()



def create(user: UserIn) -> UserPublicOut:
    
    user_id = users_repository.insert(user.model_dump())
    
    return UserPublicOut(
        user_id=user_id,
        username= user.username,
        rating=0
        )
    

#= test cases: (no users in the db) , ()
def get_top10_users() -> list[UserPublicOut]:
    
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
        UserPublicOut.from_query_result(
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
    
    users_repository.update_user_by_username(username, update_data.get_changed_fields())
    
    return UserFullOut.from_query_result(
        *users_repository.get_user_full_by_username(username)
    )
    
#= test cases: (user not found)
def deactivate_user(username: str):
    
    if not users_repository.deactivate_user(username):
        raise RefferenceNotFoundError(f"Couldn't delete user {username}.")
  
    
def _calculate_rating(likes: int, dislikes: int) -> float:
    total = likes + dislikes

    #- Prevent zero division
    if total == 0:
        return 0.0

    return round((likes / total) * math.sqrt(total), 2)
    