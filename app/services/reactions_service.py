from exceptions.app_errors import RefferenceNotFoundError, AuthorizationError
from models.reactions import ReactionResponse, ReactionType
from models.reply import ReplyResponse
from models.topic import TopicDetail
from repositories import reactions_repository
from services import replies_service, topics_service


def get_reply_reactions(reply_id: int, user: dict | None = None) -> ReactionResponse:
    """Public read. Replies of private topics are only visible to those who can see the topic."""
    _load_reply_and_topic(reply_id, user)

    return _build_response(reply_id, user["user_id"] if user else None)


def get_my_reactions(topic_id: int, user: dict) -> dict[int, ReactionType]:
    """The user's own reaction on each reply of a topic ({reply_id: like/dislike}), for highlighting
    them on the topic page in one query. Raises NotFound if the topic is hidden from this user."""
    topics_service.get_topic(topic_id, user)

    return reactions_repository.user_reactions_for_topic(user["user_id"], topic_id)


def set_reaction(user: dict, reply_id: int, reaction_type: ReactionType) -> ReactionResponse:
    """Like or dislike a reply. Reacting again with a different type switches it."""
    reply, topic = _load_reply_and_topic(reply_id, user)
    _ensure_can_react(user, reply, topic)

    existing = reactions_repository.get_reaction(user["user_id"], reply_id)

    if existing is None:
        reactions_repository.create_reaction(user["user_id"], reply_id, reaction_type)
    elif existing.reaction_type != reaction_type:
        reactions_repository.update_reaction(user["user_id"], reply_id, reaction_type)
    # same reaction again: nothing to change

    return _build_response(reply_id, user["user_id"])


def remove_reaction(user: dict, reply_id: int) -> ReactionResponse:
    reply, topic = _load_reply_and_topic(reply_id, user)
    _ensure_can_react(user, reply, topic)

    # Having no reaction to remove is not an error: the result is the same.
    reactions_repository.delete_reaction(user["user_id"], reply_id)

    return _build_response(reply_id, user["user_id"])

# Helpers

def _load_reply_and_topic(reply_id: int, user: dict | None) -> tuple[ReplyResponse, TopicDetail]:
    """Raises NotFoundError if the reply is missing or its topic is hidden from this user.
    A hidden private topic is reported as 'not found' on purpose, so its existence isn't leaked."""
    reply = replies_service.get_reply(reply_id, user)
    if reply is None:
        raise RefferenceNotFoundError(f"Reply {reply_id} not found")

    topic = topics_service.get_topic(reply.topic_id, user)
    if topic is None:
        raise RefferenceNotFoundError(f"Reply {reply_id} not found")

    return reply, topic


def _ensure_can_react(user: dict, reply: ReplyResponse, topic: TopicDetail) -> None:
    if topic.is_locked:
        raise AuthorizationError("This topic is locked")
    if reply.author_id == user["user_id"]:
        raise AuthorizationError("You can't react to your own reply")


def _build_response(reply_id: int, user_id: int | None) -> ReactionResponse:
    likes, dislikes = reactions_repository.counts_for_reply(reply_id)

    current = None
    if user_id is not None:
        stored = reactions_repository.get_reaction(user_id, reply_id)
        if stored is not None:
            current = stored.reaction_type

    return ReactionResponse(
        reply_id=reply_id,
        like_count=likes,
        dislike_count=dislikes,
        current_user_reaction=current,
    )