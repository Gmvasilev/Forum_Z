from models.user_models import UserIn, UserOut
from repositories import users_repository

import math, heapq



def cnt_active_users() -> int:
    return users_repository.count_active_users()



def create(user: UserIn) -> UserOut:
    
    user_id = users_repository.insert(user.model_dump())
    
    return UserOut(
        user_id=user_id,
        username= user.username,
        rating=0
        )
    

def get_top10_users() -> list[UserOut]:
    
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
        UserOut.from_query_result(
            *row
        )
        for row in top_10
    ]
    

    
    
def _calculate_rating(likes: int, dislikes: int) -> float:
    total = likes + dislikes

    #- Prevent zero division
    if total == 0:
        return 0.0

    return round((likes / total) * math.sqrt(total), 2)
    