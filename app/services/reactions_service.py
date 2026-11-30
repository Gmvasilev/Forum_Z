from models.reactions import ReactionRequest, ReactionResponse, ReactionType
from repositories import reactions_repository
from services import replies_service

def get_reply_reactions(reply_id: int, user_id: int | None = None) -> ReactionResponse | None:
    """Like/dislike counts for a reply, plus the current user's reaction (if logged in)."""
    if replies_service.get_reply(reply_id) is None:
        return None

    #if the replys topic is private, check that user_id is the
    #author, an invited user (accepted) or an admin. Needs topics_service.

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