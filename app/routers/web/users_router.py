from fastapi import APIRouter, Depends, Request, Response

from routers.web.web_helpers import render, require_web_auth
from services import users_service


users_router = APIRouter(tags=["Web: Users"], include_in_schema=False)


@users_router.get("/account")
def account_page(request: Request, response: Response, user: dict = Depends(require_web_auth)):
    """My account. Saving and deactivating call /api/users/me with fetch (static/js/account.js)."""
    return render(
        request, response, "users/account.html", user=user,
        account=users_service.get_user_fullinfo(user),
    )
