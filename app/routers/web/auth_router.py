from fastapi import APIRouter, Depends, Request, Response

from routers.web.web_helpers import render, require_web_guest
from services import topics_service, users_service


# Pages only: the forms post to /api/sessions and /api/users with fetch (static/js/auth.js)
auth_router = APIRouter(tags=["Web: Auth"], include_in_schema=False)


def _stats() -> dict:
    return {
        "cnt_topics": topics_service.cnt_topics(),
        "cnt_users": users_service.cnt_active_users(),
    }


@auth_router.get("/login")
def login_page(request: Request, response: Response, _: None = Depends(require_web_guest)):
    return render(request, response, "auth/login.html", stats=_stats())


@auth_router.get("/register")
def register_page(request: Request, response: Response, _: None = Depends(require_web_guest)):
    return render(request, response, "auth/register.html", stats=_stats())
