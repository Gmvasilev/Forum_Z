from exceptions.app_errors import RefferenceNotFoundError, AuthorizationError, ResourceLockedError
from models.reply import ReplyCreate, ReplyResponse, ReplyUpdate
from models.topic import TopicDetail
from repositories import replies_repository
from services import topics_service, users_service


def get_reply(reply_id: int, user: dict | None = None) -> ReplyResponse | None:
    """None if the reply doesn't exist or its topic is hidden from this user (private topic)."""
    row = replies_repository.get_by_id(reply_id)
    if row is None:
        return None

    reply = ReplyResponse.from_query_result(*row)

    if topics_service.get_topic(reply.topic_id, user) is None:
        return None

    return reply


def get_replies(topic_id: int, user: dict | None = None) -> list[ReplyResponse]:
    _load_topic(topic_id, user)

    rows = replies_repository.get_by_topic(topic_id)

    return [ReplyResponse.from_query_result(*row) for row in rows]


def create_reply(topic_id: int, data: ReplyCreate, user: dict) -> ReplyResponse:
    topic = _load_topic(topic_id, user)
    _ensure_not_blocked(user)

    if topic.is_locked:
        raise ResourceLockedError("This topic is locked")

    reply_id = replies_repository.create_reply(data.content, topic_id, user["user_id"])

    return _stored_reply(reply_id)


def update_reply(user: dict, reply_id: int, data: ReplyUpdate) -> ReplyResponse:
    reply = _load_reply(reply_id, user)

    if reply.author_id != user["user_id"]:
        raise AuthorizationError("You can only edit your own replies")
    _ensure_not_blocked(user)

    replies_repository.update_reply(reply_id, data.content)

    return _stored_reply(reply_id)


def delete_reply(user: dict, reply_id: int) -> None:
    reply = _load_reply(reply_id, user)

    if reply.author_id != user["user_id"] and user.get("role") != "admin":
        raise AuthorizationError("Not allowed to delete this reply")

    replies_repository.delete_reply(reply_id)
# Helpers

def _load_topic(topic_id: int, user: dict | None) -> TopicDetail:
    """A topic that is missing or hidden from this user (private) is reported as 'not found'."""
    topic = topics_service.get_topic(topic_id, user)
    if topic is None:
        raise RefferenceNotFoundError(f"Topic {topic_id} not found")

    return topic


def _load_reply(reply_id: int, user: dict | None) -> ReplyResponse:
    reply = get_reply(reply_id, user)
    if reply is None:
        raise RefferenceNotFoundError(f"Reply {reply_id} not found")

    return reply


def _ensure_not_blocked(user: dict) -> None:
    if users_service.is_blocked(user["user_id"]):
        raise AuthorizationError("Blocked users can't post replies")


def _stored_reply(reply_id: int) -> ReplyResponse:
    return ReplyResponse.from_query_result(*replies_repository.get_by_id(reply_id))