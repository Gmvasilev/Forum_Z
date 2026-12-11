from fastapi import APIRouter, Depends, Request, Response

from routers.web.web_helpers import optional_user, render, require_web_auth
from services import users_service


users_router = APIRouter(tags=["Web: Users"], include_in_schema=False)


@users_router.get("/account")
def account_page(request: Request, response: Response, user: dict = Depends(require_web_auth)):
    """My account. Saving and deactivating call /api/users/me with fetch (static/js/account.js)."""
    return render(
        request, response, "users/account.html", user=user,
        account=users_service.get_user_fullinfo(user),
    )


@users_router.get("/top-users")
def top_users_page(request: Request, response: Response, user: dict | None = Depends(optional_user)):
    """Public: the 10 best rated users (users_service._calculate_rating)."""
    top = users_service.get_top10_users()
    best = top[0].rating if top and top[0].rating > 0 else 1

    return render(
        request, response, "users/top.html", user=user,
        nav="top-users",
        top=top,
        best_rating=best,
        my_id=user["user_id"] if user else None,
    )
