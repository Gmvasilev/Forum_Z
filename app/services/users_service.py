from models.user_models import UserIn, UserPublicOut, UserFullOut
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
def get_full_user_info(user_data: dict):
    
    username = user_data.get("username")
    row = users_repository.get_user_full_profile_info(username)
    
    if not row:
        raise RefferenceNotFoundError(f"User {username} not found.")
    
    return UserFullOut.from_query_result(*row)

    
    
    
def _calculate_rating(likes: int, dislikes: int) -> float:
    total = likes + dislikes

    #- Prevent zero division
    if total == 0:
        return 0.0

    return round((likes / total) * math.sqrt(total), 2)
    