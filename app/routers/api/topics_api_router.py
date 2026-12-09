from typing import Annotated
from fastapi import APIRouter, Depends, Query
from starlette import status
from models.topic import Page, TopicListItem, TopicDetail, TopicListQuery, TopicCreate, TopicUpdate, TopicLockRequest, \
     TopicVisibilityRequest, BestReplyRequest
from routers.api.api_helpers import require_admin, require_auth
from services import topics_service
from exceptions.app_errors import RefferenceNotFoundError, AuthorizationError


topics_api_router = APIRouter(prefix = '/api/topics', tags=["Topics"])


@topics_api_router.get("", response_model=Page[TopicListItem])
def list_topics(query: Annotated[TopicListQuery, Query()], user: dict = Depends(require_auth)):
    return topics_service.get_all(query, user)


@topics_api_router.get("/{topic_id}", response_model=TopicDetail)
def get_topic(topic_id: int, user: dict = Depends(require_auth)):
    topic = topics_service.get_topic(topic_id, user)
    return topic


@topics_api_router.post("", response_model=TopicDetail, status_code=status.HTTP_201_CREATED)
def create_topic(data: TopicCreate, user: dict = Depends(require_auth)):
    return topics_service.create_topic(user, data)


@topics_api_router.patch("/{topic_id}", response_model=TopicDetail)
def update_topic(topic_id: int, data: TopicUpdate, user: dict = Depends(require_auth)):
    update_result = topics_service.update_topic(topic_id, user, data)
    return update_result

@topics_api_router.delete("/{topic_id}", response_model=TopicDetail, status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(topic_id: int, user: dict = Depends(require_auth)):
    topics_service.delete_topic(topic_id, user)


# --------------------- state changes ----------------------------------------------------------------------------------


@topics_api_router.put("/{topic_id}/lock", response_model=TopicDetail)
def lock_topic(topic_id: int, data: TopicLockRequest, user: dict = Depends(require_admin)):
    return topics_service.lock_topic(topic_id, user, data.is_locked)


@topics_api_router.put("/{topic_id}/visibility", response_model=TopicDetail)
def set_topic_visibility(topic_id: int, data: TopicVisibilityRequest, user: dict = Depends(require_auth)):
    topics_service.set_private(topic_id, user, data.is_private)


@topics_api_router.put("/{topic_id}/best-reply", response_model=TopicDetail)
def set_best_reply(topic_id: int, data: BestReplyRequest, user: dict = Depends(require_auth)):
    return topics_service.set_best_reply(topic_id, user, data.reply_id)


@topics_api_router.delete("/{topic_id}/best-reply", response_model=TopicDetail,
                          status_code=status.HTTP_204_NO_CONTENT
                          )
def clear_best_reply(topic_id: int, user: dict = Depends(require_auth)):
    topics_service.clear_best_reply(topic_id, user)
