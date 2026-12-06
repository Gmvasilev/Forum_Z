from fastapi import APIRouter, Depends, HTTPException, status

from models.reply import ReplyCreate, ReplyResponse, ReplyUpdate
from routers.api.api_helpers import require_auth
from services import replies_service

# /api/replies/{reply_id}
replies_api_router = APIRouter(prefix="/api/replies", tags=["Replies"])

# /api/topics/{topic_id}/replies  (a reply belongs to a topic, so the URL shows it)
topic_replies_api_router = APIRouter(prefix="/api/topics/{topic_id}/replies", tags=["Replies"])


# /api/topics/{topic_id}/replies 

@topic_replies_api_router.get("", response_model=list[ReplyResponse])
def get_topic_replies(topic_id: int):
    return replies_service.get_replies(topic_id)


@topic_replies_api_router.post("", response_model=ReplyResponse, status_code=status.HTTP_201_CREATED)
def create_reply(topic_id: int, data: ReplyCreate, current_user: dict = Depends(require_auth)):
    return replies_service.create_reply(topic_id, data, current_user["user_id"])


#  /api/replies/{reply_id} 

@replies_api_router.get("/{reply_id}", response_model=ReplyResponse)
def get_reply(reply_id: int):
    reply = replies_service.get_reply(reply_id)
    if reply is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reply not found")

    return reply


@replies_api_router.patch("/{reply_id}", response_model=ReplyResponse)
def update_reply(reply_id: int, data: ReplyUpdate, current_user: dict = Depends(require_auth)):
    result = replies_service.update_reply(current_user["user_id"], reply_id, data)

    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reply not found")
    if result is False:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own replies")

    return result


@replies_api_router.delete("/{reply_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reply(reply_id: int, current_user: dict = Depends(require_auth)):
    result = replies_service.delete_reply(current_user["user_id"], reply_id, current_user["role"])

    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reply not found")
    if result is False:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to delete this reply")