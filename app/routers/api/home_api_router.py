

from fastapi import APIRouter
from services import users_service, topics_service
from pydantic import BaseModel

class CoreData(BaseModel):
    cnt_users: int
    cnt_topics: int
    

home_api_router = APIRouter(prefix="", tags = ["Home"])

@home_api_router.get("/", response_model=CoreData)
def home():
    
    return CoreData(
        cnt_users=users_service.cnt_active_users(),
        cnt_topics= topics_service.cnt_topics()
    )
    