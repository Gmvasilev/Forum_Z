from fastapi import APIRouter, Depends, status

from models.reply import ReplyCreate, ReplyResponse, ReplyUpdate
from routers.api.api_helpers import require_auth, require_not_blocked
from routers.router_helpers import authenticate
from services import replies_service
from exceptions.app_errors import RefferenceNotFoundError

# /api/replies/{reply_id}
replies_api_router = APIRouter(prefix="/api/replies", tags=["Replies"])

# /api/topics/{topic_id}/replies  (a reply belongs to a topic, so the URL shows it)
topic_replies_api_router = APIRouter(prefix="/api/topics/{topic_id}/replies", tags=["Replies"])


#/api/topics/{topic_id}/replies 


@topic_replies_api_router.get("", response_model=list[ReplyResponse])
def get_topic_replies(topic_id: int, user: dict | None = Depends(authenticate)):
    return replies_service.get_replies(topic_id, user)


@topic_replies_api_router.post("", response_model=ReplyResponse, status_code=status.HTTP_201_CREATED)
def create_reply(topic_id: int, data: ReplyCreate, user: dict = Depends(require_not_blocked)):
    return replies_service.create_reply(topic_id, data, user)


#/api/replies/{reply_id} 

@replies_api_router.get("/{reply_id}", response_model=ReplyResponse)
def get_reply(reply_id: int, user: dict | None = Depends(authenticate)):
    reply = replies_service.get_reply(reply_id, user)
    if reply is None:
        raise RefferenceNotFoundError("Reply not found.")

    return reply


@replies_api_router.patch("/{reply_id}", response_model=ReplyResponse)
def update_reply(reply_id: int, data: ReplyUpdate, user: dict = Depends(require_not_blocked)):
    return replies_service.update_reply(user, reply_id, data)


@replies_api_router.delete("/{reply_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reply(reply_id: int, user: dict = Depends(require_auth)):
    replies_service.delete_reply(user, reply_id)