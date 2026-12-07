from fastapi import APIRouter, Depends

from models.reactions import ReactionRequest, ReactionResponse
from routers.api.api_helpers import require_auth
from routers.router_helpers import authenticate
from services import reactions_service

# /api/replies/{reply_id}/reactions  (a reaction belongs to a reply, so the URL shows it)
reactions_api_router = APIRouter(prefix="/api/replies/{reply_id}/reactions", tags=["Reactions"])


@reactions_api_router.get("", response_model=ReactionResponse)
def get_reply_reactions(reply_id: int, user: dict | None = Depends(authenticate)):
    return reactions_service.get_reply_reactions(reply_id, user)


@reactions_api_router.put("", response_model=ReactionResponse)
def set_reaction(reply_id: int, data: ReactionRequest, user: dict = Depends(require_auth)):
    return reactions_service.set_reaction(user, reply_id, data.reaction_type)


@reactions_api_router.delete("", response_model=ReactionResponse)
def remove_reaction(reply_id: int, user: dict = Depends(require_auth)):
    return reactions_service.remove_reaction(user, reply_id)