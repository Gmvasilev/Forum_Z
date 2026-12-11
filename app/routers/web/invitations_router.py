import math

from fastapi import APIRouter, Depends, Query, Request, Response

from models.invitation import InvitationListQuery
from routers.web.web_helpers import render, require_web_auth
from services import invitations_service


invitations_router = APIRouter(tags=["Web: Invitations"], include_in_schema=False)

PAGE_SIZE = 10


@invitations_router.get("/invitations")
def invitations_page(
    request: Request,
    response: Response,
    page: int = Query(default=1, ge=1),
    user: dict = Depends(require_web_auth),
):
    """My pending invitations. Accept / decline happen on the page with fetch (static/js/invitations.js)."""
    result = invitations_service.get_my_invitations(user, InvitationListQuery(page=page, limit=PAGE_SIZE))

    return render(
        request, response, "invitations.html", user=user,
        nav="invitations",
        invitations=result.items,
        total=result.total,
        page=result.page,
        last_page=max(1, math.ceil(result.total / result.limit)),
    )
