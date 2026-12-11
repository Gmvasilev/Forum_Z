from fastapi import APIRouter, Depends, Request, Response

from routers.web.web_helpers import render, require_web_auth


home_router = APIRouter(tags=["Web: Home"], include_in_schema=False)


@home_router.get("/")
def home_page(request: Request, response: Response, user: dict = Depends(require_web_auth)):
    return render(request, response, "home.html", user=user, nav="board")
