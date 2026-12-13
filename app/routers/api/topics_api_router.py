from typing import Annotated
from fastapi import APIRouter, Depends, Query
from starlette import status
from models.topic import Page, TopicListItem, TopicDetail, TopicListQuery, TopicCreate, TopicUpdate, TopicLockRequest, \
    TopicVisibilityRequest, BestReplyRequest
     
from routers.api.api_helpers import require_admin, require_auth, require_not_blocked
from routers.router_helpers import authenticate
from services import topics_service, invitations_service
from models.invitation import InvitationResponse, TopicInviteRequest, InvitationAnswerRequest, InvitationListQuery
from exceptions.app_errors import AuthenticationError


# /api/topics/{topic_id}
topics_api_router = APIRouter(prefix = '/api/topics', tags=["Topics"])

# /api/topics/{topic_id}/invitations
invitations_api_router = APIRouter(prefix= '/api/topics/{topic_id}/invitations', tags=["Invitations"])

#----- Topics ----------------------------------------------------------------------------------------------------------

@topics_api_router.get("", response_model=Page[TopicListItem])
def list_topics(query: Annotated[TopicListQuery, Query()], user: dict = Depends(authenticate)):
    
    topics = topics_service.get_all(query, user)
    
    if user is None: 
        if query.page > 1:
            raise AuthenticationError("To see more of the page topics log in.")
    return topics


@topics_api_router.get("/{topic_id}", response_model=TopicDetail)
def get_topic(topic_id: int, user: dict = Depends(authenticate)):
    return topics_service.get_topic(topic_id, user)


@topics_api_router.post("", response_model=TopicDetail, status_code=status.HTTP_201_CREATED)
def create_topic(data: TopicCreate, user: dict = Depends(require_not_blocked)):
    return topics_service.create_topic(user, data)


@topics_api_router.patch("/{topic_id}", response_model=TopicDetail)
def update_topic(topic_id: int, data: TopicUpdate, user: dict = Depends(require_not_blocked)):
    update_result = topics_service.update_topic(topic_id, user, data)
    return update_result


@topics_api_router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(topic_id: int, user: dict = Depends(require_auth)):
    topics_service.delete_topic(topic_id, user)


# ----- Topic state changes --------------------------------------------------------------------------------------------


@topics_api_router.put("/{topic_id}/lock", response_model=TopicDetail)
def lock_topic(topic_id: int, data: TopicLockRequest, user: dict = Depends(require_admin)):
    return topics_service.lock_topic(topic_id, user, data.is_locked)


@topics_api_router.put("/{topic_id}/visibility", response_model=TopicDetail)
def set_topic_visibility(topic_id: int, data: TopicVisibilityRequest, user: dict = Depends(require_not_blocked)):
    return topics_service.set_private(topic_id, user, data.is_private)


@topics_api_router.put("/{topic_id}/best-reply", response_model=TopicDetail)
def set_best_reply(topic_id: int, data: BestReplyRequest, user: dict = Depends(require_not_blocked)):
    return topics_service.set_best_reply(topic_id, user, data.reply_id)


@topics_api_router.delete("/{topic_id}/best-reply", status_code=status.HTTP_204_NO_CONTENT)
def clear_best_reply(topic_id: int, user: dict = Depends(require_not_blocked)):
    topics_service.clear_best_reply(topic_id, user)


#----- Invitations -----------------------------------------------------------------------------------------------------


@invitations_api_router.get("", response_model= Page[InvitationResponse],
                            summary= 'List everyone invited in the topic.'
                            )
def get_topic_invitations(topic_id: int, query: Annotated[InvitationListQuery, Query()],
                          user: dict = Depends(require_auth)):
    return invitations_service.get_topic_invitations(topic_id, user, query)


@invitations_api_router.post("", response_model= InvitationResponse, status_code= status.HTTP_201_CREATED,
                             summary= 'Invite a user to a private topic.')
def invite_user(topic_id: int, data: TopicInviteRequest ,user: dict = Depends(require_auth)):
    return invitations_service.invite_user(topic_id, user, data.username)


@invitations_api_router.delete("", status_code= status.HTTP_204_NO_CONTENT)
def delete_invited_user(topic_id: int, user_id: int, user: dict = Depends(require_auth)):
    return invitations_service.delete_invited_user(topic_id, user_id, user)


@invitations_api_router.put("/me", response_model= InvitationResponse, summary = 'Accept or decline an invitation, '
                                                                                 'or leave topic.')
def answer_invitation(topic_id: int, data: InvitationAnswerRequest, user: dict = Depends(require_auth)):
    """Accepted -> Declined - this is how a user leaves a private topic. Declined -> Accepted is not allowed (409)."""
    return invitations_service.answer_invitation(topic_id, user, data.status)