from models.reactions import ReactionRequest, ReactionResponse, ReactionType
from repositories import reactions_repository
from services import replies_service
from exceptions.app_errors import NotFoundError, ForbiddenError

def get_reply_reactions(reply_id: int, user_id: int | None = None) -> ReactionResponse | None:
    if replies_service.get_reply(reply_id) is None:
        return NotFoundError(f"Reply {reply_id} not found")

    #if the replys topic is private, check that user_id is the
    #author, an invited user (accepted) or an admin. Needs topics_service.

    return _build_response(reply_id, user_id)

def set_reaction(user_id: int, reply_id: int, reaction_type: ReactionType) -> ReactionResponse | bool | None:
    
    reply = replies_service.get_reply(reply_id)
    if reply is None:
        return NotFoundError(f"Reply {reply_id} not found")

    # No self reactions
    if reply.author_id == user_id:
        return ForbiddenError(f"User {user_id} can't make this action")

    # validation: for blocked users to not be able to react to topics 

    # validation: need function to validate if a topic is pravete cause if it is you cant react to it 

    # validation: for locked topics to not be able to react to locked topics

    existing = reactions_repository.get_reaction(user_id, reply_id)

    if existing is None:
        reactions_repository.create_reaction(user_id, reply_id, reaction_type)
    elif existing.reaction_type != reaction_type:
        reactions_repository.update_reaction(user_id, reply_id, reaction_type)
    # if the user uses the same reaction on a topic it doesnt stack nothing happens if it wants to change it it changes

    return _build_response(reply_id, user_id)

def remove_reaction(user_id: int, reply_id: int) -> ReactionResponse | bool | None:
    if replies_service.get_reply(reply_id) is None:
        return NotFoundError((f"Reply {reply_id} not found"))

    # validation: same blocked-user and private-topic checks as in set_reaction.

    # No reaction to remove is not an error: the result is the same (no reaction).
    reactions_repository.delete_reaction(user_id, reply_id)

    return _build_response(reply_id, user_id)

def _build_response(reply_id: int, user_id: int | None) -> ReactionResponse:
    likes, dislikes = reactions_repository.counts_for_reply(reply_id)

    current = None
    if user_id is not None:
        stored = reactions_repository.get_reaction(user_id, reply_id)
        if stored is not None:
            current = ReactionRequest(reaction_type=stored.reaction_type)

    return ReactionResponse(
        reply_id=reply_id,
        like_count=likes,
        dislike_count=dislikes,
        current_user_reaction=current,
    )